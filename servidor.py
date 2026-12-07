"""Servidor HTTPS local do projeto integrador. Python 3.10+."""
import json
import ssl
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

BASE = Path(__file__).resolve().parent
ARQUIVO_DADOS = BASE / "dados" / "horarios.json"
PASTA_CERT = BASE / "certificados"
CERTIFICADO = PASTA_CERT / "certificado-local.pem"
CHAVE = PASTA_CERT / "chave-local.pem"
HOST, PORTA = "127.0.0.1", 8443


def preparar_certificado():
    """Gera identidade TLS local. Exige 'pip install cryptography'."""
    if CERTIFICADO.exists() and CHAVE.exists():
        return
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
    except ImportError as exc:
        raise SystemExit("Instale a dependência: python -m pip install -r requirements.txt") from exc
    PASTA_CERT.mkdir(parents=True, exist_ok=True)
    chave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost (demonstração escolar)")])
    agora = datetime.now(timezone.utc)
    certificado = (
        x509.CertificateBuilder()
        .subject_name(nome).issuer_name(nome).public_key(chave.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(agora - timedelta(minutes=5))
        .not_valid_after(agora + timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(ip_address("127.0.0.1"))]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(chave, hashes.SHA256())
    )
    CHAVE.write_bytes(chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    CERTIFICADO.write_bytes(certificado.public_bytes(serialization.Encoding.PEM))
    try:
        CHAVE.chmod(0o600)
    except OSError:
        pass


def ler_dados():
    with ARQUIVO_DADOS.open("r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    if not isinstance(dados, dict) or not isinstance(dados.get("aulas"), list):
        raise ValueError("Arquivo de dados inválido")
    return dados


class API(BaseHTTPRequestHandler):
    def responder(self, codigo, objeto):
        corpo = json.dumps(objeto, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        uri = urlsplit(self.path)
        parametros = parse_qs(uri.query)
        try:
            dados = ler_dados()
            aulas = dados["aulas"]
            if uri.path == "/api/info":
                return self.responder(200, {"escola": dados["escola"], "aviso": dados["aviso"]})
            if uri.path == "/api/turmas":
                return self.responder(200, {"itens": sorted({a["turma"] for a in aulas})})
            if uri.path == "/api/professores":
                return self.responder(200, {"itens": sorted({a["professor"] for a in aulas})})
            if uri.path in ("/api/horarios/turma", "/api/horarios/professor"):
                nome = parametros.get("nome", [""])[0].strip()
                dia = parametros.get("dia", [""])[0].strip()
                if not nome or len(nome) > 100 or len(dia) > 30:
                    return self.responder(400, {"erro": "Informe um nome válido."})
                chave = "turma" if uri.path.endswith("turma") else "professor"
                validos = {a[chave] for a in aulas}
                if nome not in validos:
                    return self.responder(404, {"erro": "Turma ou professor não encontrado."})
                encontrados = [a for a in aulas if a[chave] == nome and (not dia or a["dia"] == dia)]
                ordem = {dia: indice for indice, dia in enumerate(["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"])}
                encontrados.sort(key=lambda a: (ordem.get(a["dia"], 99), a.get("aula", 0), a["inicio"], a["turma"]))
                return self.responder(200, {"itens": encontrados})
            return self.responder(404, {"erro": "Recurso não encontrado."})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("Erro interno:", exc)
            return self.responder(500, {"erro": "Falha ao carregar os horários."})

    def log_message(self, formato, *args):
        print("[Servidor]", formato % args)


def main():
    preparar_certificado()
    ssl_contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_contexto.minimum_version = ssl.TLSVersion.TLSv1_2
    ssl_contexto.load_cert_chain(str(CERTIFICADO), str(CHAVE))
    servidor = ThreadingHTTPServer((HOST, PORTA), API)
    servidor.socket = ssl_contexto.wrap_socket(servidor.socket, server_side=True)
    print(f"Servidor HTTPS iniciado em https://{HOST}:{PORTA}")
    print("Mantenha esta janela aberta enquanto usa o cliente. Ctrl+C para encerrar.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        servidor.server_close()

if __name__ == "__main__":
    main()
