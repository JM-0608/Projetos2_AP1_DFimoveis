from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ─── TipoOperacao ───────────────────────────────────────────────────────────
class TipoOperacaoBase(BaseModel):
    nome_operacao: str

class TipoOperacaoOut(TipoOperacaoBase):
    id: int
    class Config:
        from_attributes = True


# ─── TipoImovel ─────────────────────────────────────────────────────────────
class TipoImovelBase(BaseModel):
    nome_tipo_imovel: str

class TipoImovelOut(TipoImovelBase):
    id: int
    class Config:
        from_attributes = True


# ─── Imobiliaria ────────────────────────────────────────────────────────────
class ImobiliariaBase(BaseModel):
    nome_imobiliaria: str
    creci: Optional[str] = None

class ImobiliariaOut(ImobiliariaBase):
    id: int
    class Config:
        from_attributes = True


# ─── Imovel ─────────────────────────────────────────────────────────────────
class ImovelBase(BaseModel):
    endereco: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    tamanho_m2: Optional[float] = None
    preco: Optional[float] = None
    quartos: Optional[int] = None
    suites: Optional[int] = None
    vagas: Optional[int] = None
    link: Optional[str] = None

class ImovelOut(ImovelBase):
    id: int
    data_coleta: datetime
    tipo_operacao: TipoOperacaoOut
    tipo_imovel: TipoImovelOut
    imobiliaria: Optional[ImobiliariaOut] = None

    class Config:
        from_attributes = True


# ─── Resumo / Estatísticas ───────────────────────────────────────────────────
class ResumoImoveis(BaseModel):
    total_registros: int
    preco_medio: Optional[float]
    preco_minimo: Optional[float]
    preco_maximo: Optional[float]
    media_m2: Optional[float]
    media_quartos: Optional[float]
    por_tipo_operacao: dict
    por_tipo_imovel: dict
    por_bairro: dict


# ─── Parâmetros do Scraping ──────────────────────────────────────────────────
class ScrapingParams(BaseModel):
    tipo_operacao: str = "ALUGUEL"        # ALUGUEL ou VENDA
    tipo_imovel: str = "APARTAMENTO"      # APARTAMENTO, CASA, etc.
    estado: str = "DF"
    cidade: str = "PLANO PILOTO"
    bairro: str = ""                      # vazio = todos os bairros


class ScrapingResponse(BaseModel):
    mensagem: str
    registros_coletados: int
    registros_salvos: int
    erros: int
