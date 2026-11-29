import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"app"))
os.environ.setdefault("SESION_CLAVE","solo-para-base-temporal-de-pruebas")
from app import app
import negocio as n


class FlujoWeb(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old=os.environ.get("TEC_SQLITE")
        self.addCleanup(self.limpiar)
        os.environ["TEC_SQLITE"]=str(Path(self.tmp.name)/"tienda.sqlite")
        n.inicializar("AdministracionTemporal")
        self.web=app.test_client()
        self.web.get("/login")

    def limpiar(self):
        if self.old is None:
            os.environ.pop("TEC_SQLITE",None)
        else:
            os.environ["TEC_SQLITE"]=self.old

    def enviar(self,ruta,**campos):
        with self.web.session_transaction() as s:
            campos["csrf"]=s["csrf"]
        return self.web.post(ruta,data=campos,follow_redirects=True)

    def test_registro_compra_y_exportacion(self):
        self.enviar("/registro",nombre="Cliente",correo="cliente@tecno.example",clave="ClaveDeCliente2026")
        r=self.enviar("/login",correo="cliente@tecno.example",clave="ClaveDeCliente2026")
        pagina=r.get_data(as_text=True)
        self.assertIn("Teclado USB",pagina)
        folio=re.search(r'name="folio" value="([0-9a-f]{32})"',pagina)[1]
        r=self.enviar("/procesar-pedido",sku="TEC-001",sucursal="CEN",cantidad="2",folio=folio)
        self.assertIn("$600.00",r.get_data(as_text=True))
        self.assertEqual(self.web.get("/csv/ventas").status_code,403)
        self.enviar("/salir")
        self.enviar("/login",correo="admin@tecno.example",clave="AdministracionTemporal")
        self.assertIn("$600.00",self.web.get("/tablero").get_data(as_text=True))
        self.assertIn("600.00",self.web.get("/csv/ventas").get_data(as_text=True))
        self.assertIn("Centro,Teclado USB,TEC-001,8",self.web.get("/csv/inventario").get_data(as_text=True))
        self.assertEqual(self.web.get("/health").json["base"],"conectada")

    def test_csrf_y_salud(self):
        self.assertEqual(self.web.post("/login",data={}).status_code,400)
        self.assertEqual(self.web.get("/health").status_code,200)
