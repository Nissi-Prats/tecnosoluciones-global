import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"app"))
import negocio as n
from importe import handler


def calcular(precio, cant):
    return handler({"cantidad":cant,"precio_centavos":precio},None)["total_centavos"]


class Compra(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old=os.environ.get("TEC_SQLITE")
        self.addCleanup(self.limpiar)
        os.environ["TEC_SQLITE"]=str(Path(self.tmp.name)/"db.sqlite")
        n.inicializar("ClaveDeLaboratorio-2026")
        with n.sesion() as db:
            n.nuevo_usuario(db,"Cliente","cliente@tecno.example","ClaveDeCliente-2026")
            u=n.uno(db,"SELECT id,clave_hash FROM usuarios WHERE correo=?",("cliente@tecno.example",))
        self.usuario=u["id"]
        self.assertTrue(n.comprobar_clave("ClaveDeCliente-2026",u["clave_hash"]))

    def limpiar(self):
        if self.old is None:
            os.environ.pop("TEC_SQLITE",None)
        else:
            os.environ["TEC_SQLITE"]=self.old

    def comprar(self,cantidad,folio=None):
        return n.registrar_pedido(self.usuario,"CEN","TEC-001",cantidad,folio or uuid4().hex,calcular)

    def stock(self,sucursal):
        return next(p for p in n.catalogo(sucursal) if p["sku"]=="TEC-001")["existencias"]

    def test_compra_reintento_y_conservacion(self):
        self.assertEqual(self.stock("CEN"),10)
        self.assertEqual(self.stock("NOR"),4)
        folio=self.comprar(2)
        self.comprar(2,folio)
        n.inicializar("OtraContraseña-2026")
        self.assertEqual((self.stock("CEN"),self.stock("NOR")),(8,4))
        ventas=n.ventas(self.usuario)
        self.assertEqual(len(ventas),1)
        self.assertEqual(ventas[0]["total_centavos"],60000)

    def test_cantidad_superior_al_stock(self):
        with self.assertRaises(n.Regla):
            self.comprar(11)
        self.assertEqual(self.stock("CEN"),10)
        self.assertEqual(n.ventas(self.usuario),[])

    def test_edicion_y_alta(self):
        n.ajustar_stock("NOR","TEC-002",9)
        n.guardar_producto("TEC-004","Accesorio",7000,"mouse.png")
        self.assertEqual(len(n.existencias()),20)
        self.assertTrue(any(p["sku"]=="TEC-004" for p in n.catalogo("SUR")))

    def test_lambda_fallida_no_guarda_pedido(self):
        with self.assertRaises(RuntimeError):
            n.registrar_pedido(self.usuario,"CEN","TEC-001",2,uuid4().hex,lambda *_:0)
        self.assertEqual(self.stock("CEN"),10)
        self.assertEqual(n.ventas(),[])

    def test_dos_compras_finales_no_agotan_dos_veces(self):
        def intentar(_):
            try:
                self.comprar(8)
                return True
            except n.Regla:
                return False
        with ThreadPoolExecutor(max_workers=2) as hilo:
            self.assertEqual(sorted(hilo.map(intentar,[0,1])),[False,True])
        self.assertEqual(self.stock("CEN"),2)
        self.assertEqual(len(n.ventas()),1)
