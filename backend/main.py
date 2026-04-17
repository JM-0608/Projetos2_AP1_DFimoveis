import logging
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from backend import models
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import engine, get_db
from backend import schemas
from backend.scraper import raspar_imoveis, tratar_dados

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ─── Startup: cria tabelas automaticamente ──────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    _seed_tipos()   # popula tipos fixos se ainda não existirem
    yield


def _seed_tipos():
    """Garante que TipoOperacao e TipoImovel existam no banco."""
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        for nome in ["ALUGUEL", "VENDA"]:
            if not db.query(models.TipoOperacao).filter_by(nome_operacao=nome).first():
                db.add(models.TipoOperacao(nome_operacao=nome))
        for nome in ["APARTAMENTO", "CASA", "KITNET", "STUDIO", "COBERTURA", "SOBRADO"]:
            if not db.query(models.TipoImovel).filter_by(nome_tipo_imovel=nome).first():
                db.add(models.TipoImovel(nome_tipo_imovel=nome))
        db.commit()
    finally:
        db.close()


app = FastAPI(
    title="DB_DFImóveis API",
    description="API de scraping e consulta de imóveis do Distrito Federal",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Helpers de persistência ────────────────────────────────────────────────
def _get_or_create_tipo_operacao(db: Session, nome: str) -> models.TipoOperacao:
    obj = db.query(models.TipoOperacao).filter_by(nome_operacao=nome.upper()).first()
    if not obj:
        obj = models.TipoOperacao(nome_operacao=nome.upper())
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_tipo_imovel(db: Session, nome: str) -> models.TipoImovel:
    obj = db.query(models.TipoImovel).filter_by(nome_tipo_imovel=nome.upper()).first()
    if not obj:
        obj = models.TipoImovel(nome_tipo_imovel=nome.upper())
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_imobiliaria(db: Session, nome: str) -> Optional[models.Imobiliaria]:
    if not nome:
        return None
    obj = db.query(models.Imobiliaria).filter_by(nome_imobiliaria=nome).first()
    if not obj:
        obj = models.Imobiliaria(nome_imobiliaria=nome)
        db.add(obj)
        db.flush()
    return obj


def _salvar_imoveis(db: Session, dados_tratados: list) -> dict:
    salvos = 0
    erros = 0
    for dado in dados_tratados:
        try:
            tipo_op = _get_or_create_tipo_operacao(db, dado["tipo_operacao"])
            tipo_im = _get_or_create_tipo_imovel(db, dado["tipo_imovel"])
            imob = _get_or_create_imobiliaria(db, dado.get("imobiliaria") or "")

            imovel = models.Imovel(
                endereco=dado.get("endereco"),
                bairro=dado.get("bairro"),
                cidade=dado.get("cidade"),
                tamanho_m2=dado.get("tamanho_m2"),
                preco=dado.get("preco"),
                quartos=dado.get("quartos"),
                suites=dado.get("suites"),
                vagas=dado.get("vagas"),
                link=dado.get("link"),
                tipo_operacao_id=tipo_op.id,
                tipo_imovel_id=tipo_im.id,
                imobiliaria_id=imob.id if imob else None,
            )
            db.add(imovel)
            salvos += 1
        except Exception as e:
            logger.error(f"Erro ao salvar imóvel: {e}")
            erros += 1

    db.commit()
    return {"salvos": salvos, "erros": erros}


# ════════════════════════════════════════════════════════════════════════════
# ROTAS
# ════════════════════════════════════════════════════════════════════════════

# ─── POST /scraping/run ─────────────────────────────────────────────────────
@app.post(
    "/scraping/run",
    response_model=schemas.ScrapingResponse,
    summary="Executa o webscraping e salva os dados no banco",
    tags=["Scraping"],
)
def run_scraping(params: schemas.ScrapingParams, db: Session = Depends(get_db)):
    """
    Dispara o scraper no DFImóveis com os parâmetros informados.
    Pode ser chamado manualmente ou por um cron job (diariamente).
    """
    logger.info(f"Iniciando scraping: {params}")
    try:
        dados_brutos = raspar_imoveis(
            tipo_operacao=params.tipo_operacao,
            tipo_imovel=params.tipo_imovel,
            estado=params.estado,
            cidade=params.cidade,
            bairro=params.bairro,
            headless=False,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro no scraping: {str(e)}")

    dados_tratados = tratar_dados(dados_brutos)
    resultado = _salvar_imoveis(db, dados_tratados)

    return schemas.ScrapingResponse(
        mensagem="Scraping concluído com sucesso",
        registros_coletados=len(dados_brutos),
        registros_salvos=resultado["salvos"],
        erros=resultado["erros"],
    )


# ─── GET /imoveis ────────────────────────────────────────────────────────────
@app.get(
    "/imoveis",
    response_model=List[schemas.ImovelOut],
    summary="Lista imóveis com filtros opcionais",
    tags=["Imóveis"],
)
def listar_imoveis(
    tipo_operacao: Optional[str] = Query(None, description="ALUGUEL ou VENDA"),
    tipo_imovel: Optional[str] = Query(None, description="APARTAMENTO, CASA..."),
    bairro: Optional[str] = Query(None),
    cidade: Optional[str] = Query(None),
    preco_min: Optional[float] = Query(None),
    preco_max: Optional[float] = Query(None),
    quartos_min: Optional[int] = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0),
    db: Session = Depends(get_db),
):
    q = db.query(models.Imovel)

    if tipo_operacao:
        q = q.join(models.TipoOperacao).filter(
            models.TipoOperacao.nome_operacao == tipo_operacao.upper()
        )
    if tipo_imovel:
        q = q.join(models.TipoImovel).filter(
            models.TipoImovel.nome_tipo_imovel == tipo_imovel.upper()
        )
    if bairro:
        q = q.filter(models.Imovel.bairro.ilike(f"%{bairro}%"))
    if cidade:
        q = q.filter(models.Imovel.cidade.ilike(f"%{cidade}%"))
    if preco_min is not None:
        q = q.filter(models.Imovel.preco >= preco_min)
    if preco_max is not None:
        q = q.filter(models.Imovel.preco <= preco_max)
    if quartos_min is not None:
        q = q.filter(models.Imovel.quartos >= quartos_min)

    return q.order_by(models.Imovel.data_coleta.desc()).offset(offset).limit(limit).all()


# ─── GET /imoveis/resumo ─────────────────────────────────────────────────────
@app.get(
    "/imoveis/resumo",
    response_model=schemas.ResumoImoveis,
    summary="Estatísticas e resumo dos imóveis cadastrados",
    tags=["Imóveis"],
)
def resumo_imoveis(db: Session = Depends(get_db)):
    total = db.query(func.count(models.Imovel.id)).scalar() or 0
    preco_medio = db.query(func.avg(models.Imovel.preco)).scalar()
    preco_min = db.query(func.min(models.Imovel.preco)).scalar()
    preco_max = db.query(func.max(models.Imovel.preco)).scalar()
    media_m2 = db.query(func.avg(models.Imovel.tamanho_m2)).scalar()
    media_qtos = db.query(func.avg(models.Imovel.quartos)).scalar()

    # Agrupamentos
    por_operacao = {
        r[0]: r[1]
        for r in db.query(
            models.TipoOperacao.nome_operacao, func.count(models.Imovel.id)
        )
        .join(models.Imovel)
        .group_by(models.TipoOperacao.nome_operacao)
        .all()
    }

    por_tipo = {
        r[0]: r[1]
        for r in db.query(
            models.TipoImovel.nome_tipo_imovel, func.count(models.Imovel.id)
        )
        .join(models.Imovel)
        .group_by(models.TipoImovel.nome_tipo_imovel)
        .all()
    }

    por_bairro = {
        r[0] or "Não informado": r[1]
        for r in db.query(models.Imovel.bairro, func.count(models.Imovel.id))
        .group_by(models.Imovel.bairro)
        .order_by(func.count(models.Imovel.id).desc())
        .limit(10)
        .all()
    }

    return schemas.ResumoImoveis(
        total_registros=total,
        preco_medio=round(preco_medio, 2) if preco_medio else None,
        preco_minimo=preco_min,
        preco_maximo=preco_max,
        media_m2=round(media_m2, 2) if media_m2 else None,
        media_quartos=round(media_qtos, 2) if media_qtos else None,
        por_tipo_operacao=por_operacao,
        por_tipo_imovel=por_tipo,
        por_bairro=por_bairro,
    )


# ─── GET /imoveis/{id} ───────────────────────────────────────────────────────
@app.get(
    "/imoveis/{imovel_id}",
    response_model=schemas.ImovelOut,
    tags=["Imóveis"],
)
def detalhe_imovel(imovel_id: int, db: Session = Depends(get_db)):
    imovel = db.query(models.Imovel).filter(models.Imovel.id == imovel_id).first()
    if not imovel:
        raise HTTPException(status_code=404, detail="Imóvel não encontrado")
    return imovel


# ─── GET /imobiliarias ───────────────────────────────────────────────────────
@app.get(
    "/imobiliarias",
    response_model=List[schemas.ImobiliariaOut],
    tags=["Imobiliárias"],
)
def listar_imobiliarias(db: Session = Depends(get_db)):
    return db.query(models.Imobiliaria).order_by(models.Imobiliaria.nome_imobiliaria).all()


# ─── GET /health ─────────────────────────────────────────────────────────────
@app.get("/health", tags=["Sistema"])
def health_check():
    return {"status": "ok", "mensagem": "API DFImóveis rodando!"}
