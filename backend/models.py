from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database import Base


class TipoOperacao(Base):
    """ALUGUEL ou VENDA"""
    __tablename__ = "tipo_operacao"

    id = Column(Integer, primary_key=True, index=True)
    nome_operacao = Column(String(50), unique=True, nullable=False)

    imoveis = relationship("Imovel", back_populates="tipo_operacao")


class TipoImovel(Base):
    """APARTAMENTO, CASA, etc."""
    __tablename__ = "tipo_imovel"

    id = Column(Integer, primary_key=True, index=True)
    nome_tipo_imovel = Column(String(50), unique=True, nullable=False)

    imoveis = relationship("Imovel", back_populates="tipo_imovel")


class Imobiliaria(Base):
    __tablename__ = "imobiliaria"

    id = Column(Integer, primary_key=True, index=True)
    creci = Column(String(50), nullable=True)
    nome_imobiliaria = Column(String(150), unique=True, nullable=False)

    imoveis = relationship("Imovel", back_populates="imobiliaria")


class Imovel(Base):
    __tablename__ = "imoveis"

    id = Column(Integer, primary_key=True, index=True)
    endereco = Column(String(300), nullable=True)
    bairro = Column(String(100), nullable=True)
    cidade = Column(String(100), nullable=True)
    tamanho_m2 = Column(Float, nullable=True)
    preco = Column(Float, nullable=True)
    quartos = Column(Integer, nullable=True)
    suites = Column(Integer, nullable=True)
    vagas = Column(Integer, nullable=True)
    link = Column(String(500), nullable=True)
    data_coleta = Column(DateTime, default=datetime.utcnow)

    # FKs conforme diagrama do quadro
    imobiliaria_id = Column(Integer, ForeignKey("imobiliaria.id"), nullable=True)
    tipo_operacao_id = Column(Integer, ForeignKey("tipo_operacao.id"), nullable=False)
    tipo_imovel_id = Column(Integer, ForeignKey("tipo_imovel.id"), nullable=False)

    imobiliaria = relationship("Imobiliaria", back_populates="imoveis")
    tipo_operacao = relationship("TipoOperacao", back_populates="imoveis")
    tipo_imovel = relationship("TipoImovel", back_populates="imoveis")
