from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import date
import os


app = Flask(__name__)

# Não coloque a chave direto no código em produção.
# No Render, crie uma variável de ambiente chamada SECRET_KEY.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "chave-local-apenas-para-teste")


def pegar_database_url():
    database_url = os.environ.get("DATABASE_URL")

    # Para testar localmente sem Postgres, usa SQLite.
    if not database_url:
        return "sqlite:///dashboard.db"

    # Alguns serviços entregam a URL começando com postgres://.
    # O SQLAlchemy usa o formato postgresql:// ou postgresql+psycopg2://.
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    return database_url


app.config["SQLALCHEMY_DATABASE_URI"] = pegar_database_url()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Alteracao(db.Model):
    __tablename__ = "alteracoes"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    descricao = db.Column(db.Text, nullable=False)
    data = db.Column(db.Date, nullable=False, default=date.today)

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "valor": self.valor,
            "descricao": self.descricao,
            "data": self.data.strftime("%Y-%m-%d")
        }


@app.route("/")
def index():
    alteracoes_db = Alteracao.query.order_by(
        Alteracao.data.asc(),
        Alteracao.id.asc()
    ).all()

    alteracoes = [item.to_dict() for item in alteracoes_db]

    return render_template("index.html", alteracoes=alteracoes)


@app.route("/alteracao/adicionar", methods=["POST"])
def adicionar_alteracao():
    dados = request.get_json()

    if not dados:
        return jsonify({"erro": "Nenhum dado recebido."}), 400

    nome = dados.get("nome", "").strip()
    valor = dados.get("valor")
    descricao = dados.get("descricao", "").strip()

    if not nome:
        return jsonify({"erro": "O nome é obrigatório."}), 400

    if valor is None:
        return jsonify({"erro": "O valor é obrigatório."}), 400

    if not descricao:
        return jsonify({"erro": "A descrição é obrigatória."}), 400

    try:
        valor = float(valor)
    except ValueError:
        return jsonify({"erro": "Valor inválido."}), 400

    nova_alteracao = Alteracao(
        nome=nome,
        valor=valor,
        descricao=descricao,
        data=date.today()
    )

    db.session.add(nova_alteracao)
    db.session.commit()

    return jsonify({
        "mensagem": "Alteração adicionada com sucesso.",
        "alteracao": nova_alteracao.to_dict()
    }), 201


@app.route("/alteracao/<int:id>/deletar", methods=["POST"])
def deletar_alteracao(id):
    alteracao = Alteracao.query.get_or_404(id)

    db.session.delete(alteracao)
    db.session.commit()

    return jsonify({
        "mensagem": "Alteração deletada com sucesso."
    })


@app.route("/api/alteracoes")
def api_alteracoes():
    alteracoes_db = Alteracao.query.order_by(
        Alteracao.data.asc(),
        Alteracao.id.asc()
    ).all()

    alteracoes = [item.to_dict() for item in alteracoes_db]

    return jsonify(alteracoes)


def criar_banco():
    with app.app_context():
        db.create_all()


if __name__ == "__main__":
    criar_banco()
    app.run(debug=True)