import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import Integer, String, Float, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

# =========================================
# CONFIGURACIÓN FASTAPI
# =========================================
app = FastAPI(title="Market-Place-Inc Monolito")

# =========================================
# CONFIGURACIÓN BASE DE DATOS
# Cambiá usuario y contraseña por los tuyos
# =========================================
DATABASE_URL = "mysql+aiomysql://root:1zetaa23@localhost/monolito"

engine = create_async_engine(
    DATABASE_URL,
    echo=True,
    pool_size=5,
    max_overflow=10,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# =========================================
# MODELOS ORM
# =========================================
class Base(DeclarativeBase):
    pass


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nombre: Mapped[str] = mapped_column(String(100))
    descripcion: Mapped[str] = mapped_column(String(255))
    precio: Mapped[float] = mapped_column(Float)
    stock: Mapped[int] = mapped_column(Integer)


class PedidoORM(Base):
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"))
    cantidad: Mapped[int] = mapped_column(Integer)
    total: Mapped[float] = mapped_column(Float)


# =========================================
# SCHEMAS PYDANTIC
# =========================================
class CrearPedidoRequest(BaseModel):
    producto_id: int
    cantidad: int


# =========================================
# DEPENDENCIA DB
# =========================================
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


# =========================================
# STARTUP: CREAR TABLAS Y CARGAR DATOS
# =========================================
@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Producto))
        productos = result.scalars().all()

        if not productos:
            session.add_all(
                [
                    Producto(
                        nombre="Notebook Lenovo",
                        descripcion="Notebook 16GB RAM 512GB SSD",
                        precio=850000,
                        stock=10,
                    ),
                    Producto(
                        nombre="Mouse Logitech",
                        descripcion="Mouse inalámbrico",
                        precio=25000,
                        stock=30,
                    ),
                    Producto(
                        nombre="Teclado Redragon",
                        descripcion="Teclado mecánico RGB",
                        precio=70000,
                        stock=15,
                    ),
                ]
            )
            await session.commit()


# =========================================
# ENDPOINTS
# =========================================
@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/products")
async def listar_productos(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Producto))
    productos = result.scalars().all()

    return [
        {
            "id": p.id,
            "nombre": p.nombre,
            "descripcion": p.descripcion,
            "precio": p.precio,
            "stock": p.stock,
        }
        for p in productos
    ]


@app.get("/products/{producto_id}")
async def obtener_producto(producto_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Producto).where(Producto.id == producto_id)
    )
    producto = result.scalar_one_or_none()

    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    return {
        "id": producto.id,
        "nombre": producto.nombre,
        "descripcion": producto.descripcion,
        "precio": producto.precio,
        "stock": producto.stock,
    }


@app.post("/orders", status_code=201)
async def crear_pedido(req: CrearPedidoRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Producto).where(Producto.id == req.producto_id)
    )
    producto = result.scalar_one_or_none()

    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    if producto.stock < req.cantidad:
        raise HTTPException(status_code=400, detail="Stock insuficiente")

    # Simulación del pago lento
    # Esto NO bloquea el event loop, pero la operación queda abierta
    await asyncio.sleep(3)

    producto.stock -= req.cantidad

    pedido = PedidoORM(
        producto_id=req.producto_id,
        cantidad=req.cantidad,
        total=producto.precio * req.cantidad,
    )
    db.add(pedido)

    await db.commit()
    await db.refresh(pedido)

    return {
        "mensaje": "Pedido creado correctamente",
        "pedido_id": pedido.id,
        "producto_id": pedido.producto_id,
        "cantidad": pedido.cantidad,
        "total": pedido.total,
    }