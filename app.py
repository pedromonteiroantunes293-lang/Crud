from flask import Flask, render_template, request, redirect, url_for, flash, send_file, abort
import sqlite3
import re
import io
import qrcode

app = Flask(__name__, static_folder="Static", static_url_path="/static")
app.secret_key = "uma-chavesecreta-simples"

BANCO = "biblioteca.db"


def conectar_banco():
    conexao = sqlite3.connect(BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao


def validar_numero_decimal(valor):
    try:
        float(valor)
        return True
    except ValueError:
        return False


def validar_numero_inteiro(valor):
    try:
        int(valor)
        return True
    except ValueError:
        return False


def validar_telefone(telefone):
    telefone_limpo = telefone.replace(" ", "")
    telefone_limpo = telefone_limpo.replace("-", "")
    telefone_limpo = telefone_limpo.replace("(", "")
    telefone_limpo = telefone_limpo.replace(")", "")

    if telefone_limpo == "":
        return True

    return telefone_limpo.isdigit()


def validar_email(email):
    if email == "":
        return True

    padrao_email = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
    return re.match(padrao_email, email) is not None


def validar_dados_livro(titulo, autor, ano, preco, estoque):
    if not titulo.strip():
        return "Título é obrigatório."

    if not autor.strip(): 
        return "Autor é obrigatório."

    if ano and not validar_numero_inteiro(ano):
        return "O ano deve conter apenas números inteiros."

    if not validar_numero_decimal(preco):
        return "O preço deve conter apenas números."

    if not validar_numero_inteiro(estoque):
        return "O estoque deve conter apenas números inteiros."

    if float(preco) < 0:
        return "O preço não pode ser negativo."

    if int(estoque) < 0:
        return "O estoque não pode ser negativo."

    return None


def validar_dados_leitor(nome, telefone, email):
    if not nome.strip():
        return "Nome do leitor é obrigatório."

    if not validar_telefone(telefone):
        return "O telefone deve conter apenas números, espaços, hífen ou parênteses."

    if not validar_email(email):
        return "O e-mail deve ser válido."

    return None


def gerar_codigo_qr(prefix, id_val):
    return f"{prefix}-{id_val:06d}"


@app.route('/livro_qr/<int:id>')
def livro_qr(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()
    cursor.execute("SELECT codigo_qr FROM livros WHERE id = ?", (id,))
    livro = cursor.fetchone()

    if not livro:
        conexao.close()
        abort(404)

    codigo_qr = livro["codigo_qr"]
    if not codigo_qr:
        codigo_qr = gerar_codigo_qr("LIVRO", id)
        cursor.execute("UPDATE livros SET codigo_qr = ? WHERE id = ?", (codigo_qr, id))
        conexao.commit()

    conexao.close()

    image_buffer = io.BytesIO()
    qr_image = qrcode.make(codigo_qr)
    qr_image.save(image_buffer, format="PNG")
    image_buffer.seek(0)

    return send_file(
        image_buffer,
        mimetype="image/png",
        download_name=f"qr_livro_{id}.png",
        as_attachment=False
    )


def criar_tabelas():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS livros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            ano INTEGER,
            categoria TEXT,
            preco REAL DEFAULT 0,
            estoque INTEGER DEFAULT 0,
            pedido TEXT DEFAULT '',
            codigo_qr TEXT DEFAULT ''
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leitores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            telefone TEXT,
            email TEXT,
            codigo_qr TEXT DEFAULT ''
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emprestimos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            leitor_id INTEGER NOT NULL,
            livro_id INTEGER NOT NULL,
            data_validade TEXT,
            status TEXT DEFAULT 'Pendente',
            FOREIGN KEY (leitor_id) REFERENCES leitores(id),
            FOREIGN KEY (livro_id) REFERENCES livros(id)
        )
    """)

    conexao.commit()
    conexao.close()


def atualizar_tabela_livros():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("PRAGMA table_info(livros)")
    colunas = [coluna["name"] for coluna in cursor.fetchall()]

    if "preco" not in colunas:
        cursor.execute("ALTER TABLE livros ADD COLUMN preco REAL DEFAULT 0")

    if "estoque" not in colunas:
        cursor.execute("ALTER TABLE livros ADD COLUMN estoque INTEGER DEFAULT 0")

    if "pedido" not in colunas:
        cursor.execute("ALTER TABLE livros ADD COLUMN pedido TEXT DEFAULT ''")

    if "codigo_qr" not in colunas:
        cursor.execute("ALTER TABLE livros ADD COLUMN codigo_qr TEXT DEFAULT ''")

    cursor.execute("SELECT id FROM livros WHERE codigo_qr IS NULL OR codigo_qr = ''")
    livros_sem_codigo = cursor.fetchall()
    for livro in livros_sem_codigo:
        codigo_qr = gerar_codigo_qr("LIVRO", livro["id"])
        cursor.execute("UPDATE livros SET codigo_qr = ? WHERE id = ?", (codigo_qr, livro["id"]))

    conexao.commit()
    conexao.close()


def atualizar_tabela_leitores():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("PRAGMA table_info(leitores)")
    colunas = [coluna["name"] for coluna in cursor.fetchall()]

    if "codigo_qr" not in colunas:
        cursor.execute("ALTER TABLE leitores ADD COLUMN codigo_qr TEXT DEFAULT ''")

    cursor.execute("SELECT id FROM leitores WHERE codigo_qr IS NULL OR codigo_qr = ''")
    leitores_sem_codigo = cursor.fetchall()
    for leitor in leitores_sem_codigo:
        codigo_qr = gerar_codigo_qr("LEITOR", leitor["id"])
        cursor.execute("UPDATE leitores SET codigo_qr = ? WHERE id = ?", (codigo_qr, leitor["id"]))

    conexao.commit()
    conexao.close()


def atualizar_tabela_emprestimos():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("PRAGMA table_info(emprestimos)")
    colunas = [coluna["name"] for coluna in cursor.fetchall()]

    if "data_validade" not in colunas:
        cursor.execute("ALTER TABLE emprestimos ADD COLUMN data_validade TEXT")

    conexao.commit()
    conexao.close()


@app.route("/")
def index():
    busca = request.args.get("busca", "").strip()
    conexao = conectar_banco()
    cursor = conexao.cursor()

    if busca:
        termo = f"%{busca}%"
        cursor.execute(
            "SELECT * FROM livros WHERE titulo LIKE ? OR autor LIKE ? ORDER BY id",
            (termo, termo)
        )
    else:
        cursor.execute("SELECT * FROM livros ORDER BY id")

    livros = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM livros")
    total_livros = cursor.fetchone()["total"]

    cursor.execute("SELECT SUM(estoque) AS total_estoque FROM livros")
    total_estoque = cursor.fetchone()["total_estoque"] or 0

    cursor.execute("SELECT COUNT(*) AS sem_estoque FROM livros WHERE estoque <= 0")
    sem_estoque = cursor.fetchone()["sem_estoque"]

    conexao.close()

    return render_template(
        "index.html",
        livros=livros,
        busca=busca,
        total_livros=total_livros,
        total_estoque=total_estoque,
        sem_estoque=sem_estoque
    )


@app.route("/adicionar", methods=["GET", "POST"])
def adicionar():
    if request.method == "POST":
        titulo = request.form["titulo"]
        autor = request.form["autor"]
        ano = request.form["ano"]
        categoria = request.form["categoria"]
        preco = request.form["preco"]
        estoque = request.form["estoque"]
        pedido = request.form["pedido"]

        erro = validar_dados_livro(titulo, autor, ano, preco, estoque)
        if erro:
            flash(erro, "danger")
            return render_template(
                "adicionar.html",
                titulo=titulo,
                autor=autor,
                ano=ano,
                categoria=categoria,
                preco=preco,
                estoque=estoque,
                pedido=pedido
            )

        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute("""
            INSERT INTO livros (titulo, autor, ano, categoria, preco, estoque, pedido)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (titulo, autor, ano, categoria, preco, estoque, pedido))

        livro_id = cursor.lastrowid
        codigo_qr = gerar_codigo_qr("LIVRO", livro_id)
        cursor.execute("UPDATE livros SET codigo_qr = ? WHERE id = ?", (codigo_qr, livro_id))

        conexao.commit()
        conexao.close()

        flash("Livro cadastrado com sucesso!", "success")
        return redirect(url_for("index"))

    return render_template("adicionar.html")


@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    if request.method == "POST":
        titulo = request.form["titulo"]
        autor = request.form["autor"]
        ano = request.form["ano"]
        categoria = request.form["categoria"]
        preco = request.form["preco"]
        estoque = request.form["estoque"]
        pedido = request.form["pedido"]

        erro = validar_dados_livro(titulo, autor, ano, preco, estoque)
        if erro:
            flash(erro, "danger")
            return render_template(
                "editar.html",
                livro={
                    'id': id,
                    'titulo': titulo,
                    'autor': autor,
                    'ano': ano,
                    'categoria': categoria,
                    'preco': preco,
                    'estoque': estoque,
                    'pedido': pedido
                }
            )

        cursor.execute("""
            UPDATE livros
            SET titulo = ?, autor = ?, ano = ?, categoria = ?, preco = ?, estoque = ?, pedido = ?
            WHERE id = ?
        """, (titulo, autor, ano, categoria, preco, estoque, pedido, id))

        conexao.commit()
        conexao.close()

        flash("Livro atualizado com sucesso!", "success")
        return redirect(url_for("index"))

    cursor.execute("SELECT * FROM livros WHERE id = ?", (id,))
    livro = cursor.fetchone()

    conexao.close()

    return render_template("editar.html", livro=livro)


@app.route("/excluir/<int:id>")
def excluir(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM livros WHERE id = ?", (id,))

    conexao.commit()
    conexao.close()

    flash("Livro excluído com sucesso.", "success")
    return redirect(url_for("index"))


@app.route("/repor_estoque/<int:id>")
def repor_estoque(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("UPDATE livros SET estoque = estoque + 1 WHERE id = ?", (id,))

    conexao.commit()
    conexao.close()

    flash("Estoque atualizado com sucesso.", "success")
    return redirect(url_for("index"))


@app.route("/leitores")
def leitores():
    busca = request.args.get("busca", "").strip()
    conexao = conectar_banco()
    cursor = conexao.cursor()

    if busca:
        termo = f"%{busca}%"
        cursor.execute(
            "SELECT * FROM leitores WHERE nome LIKE ? OR email LIKE ? ORDER BY id",
            (termo, termo,)
        )
    else:
        cursor.execute("SELECT * FROM leitores ORDER BY id")

    leitores = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total_leitores FROM leitores")
    total_leitores = cursor.fetchone()["total_leitores"]

    cursor.execute("SELECT COUNT(*) AS pendentes FROM emprestimos WHERE status = 'Pendente'")
    emprestimos_pendentes = cursor.fetchone()["pendentes"]

    cursor.execute("SELECT COUNT(*) AS devolvidos FROM emprestimos WHERE status = 'Devolvido'")
    emprestimos_devolvidos = cursor.fetchone()["devolvidos"]

    conexao.close()

    return render_template(
        "leitores.html",
        leitores=leitores,
        busca=busca,
        total_leitores=total_leitores,
        emprestimos_pendentes=emprestimos_pendentes,
        emprestimos_devolvidos=emprestimos_devolvidos
    )


@app.route("/adicionar_leitor", methods=["GET", "POST"])
def adicionar_leitor():
    if request.method == "POST":
        nome = request.form["nome"]
        telefone = request.form["telefone"]
        email = request.form["email"]

        erro = validar_dados_leitor(nome, telefone, email)
        if erro:
            flash(erro, "danger")
            return render_template(
                "adicionar_leitor.html",
                nome=nome,
                telefone=telefone,
                email=email
            )

        conexao = conectar_banco()
        cursor = conexao.cursor()

        if email.strip() != "":
            cursor.execute("SELECT id FROM leitores WHERE email = ?", (email.strip(),))
            leitor_existente = cursor.fetchone()
            if leitor_existente:
                conexao.close()
                flash("Este e-mail já está cadastrado.", "danger")
                return render_template(
                    "adicionar_leitor.html",
                    nome=nome,
                    telefone=telefone,
                    email=email
                )

        cursor.execute("""
            INSERT INTO leitores (nome, telefone, email)
            VALUES (?, ?, ?)
        """, (nome, telefone, email))

        leitor_id = cursor.lastrowid
        codigo_qr = gerar_codigo_qr("LEITOR", leitor_id)
        cursor.execute("UPDATE leitores SET codigo_qr = ? WHERE id = ?", (codigo_qr, leitor_id))

        conexao.commit()
        conexao.close()

        flash("Leitor cadastrado com sucesso!", "success")
        return redirect(url_for("leitores"))

    return render_template("adicionar_leitor.html")


@app.route("/editar_leitor/<int:id>", methods=["GET", "POST"])
def editar_leitor(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    if request.method == "POST":
        nome = request.form["nome"]
        telefone = request.form["telefone"]
        email = request.form["email"]

        erro = validar_dados_leitor(nome, telefone, email)
        if erro:
            flash(erro, "danger")
            return render_template(
                "editar_leitor.html",
                leitor={
                    'id': id,
                    'nome': nome,
                    'telefone': telefone,
                    'email': email
                }
            )

        if email.strip() != "":
            cursor.execute("SELECT id FROM leitores WHERE email = ? AND id != ?", (email.strip(), id))
            leitor_existente = cursor.fetchone()
            if leitor_existente:
                conexao.close()
                flash("Este e-mail já está cadastrado.", "danger")
                return render_template(
                    "editar_leitor.html",
                    leitor={
                        'id': id,
                        'nome': nome,
                        'telefone': telefone,
                        'email': email
                    }
                )

        cursor.execute("""
            UPDATE leitores
            SET nome = ?, telefone = ?, email = ?
            WHERE id = ?
        """, (nome, telefone, email, id))

        conexao.commit()
        conexao.close()

        flash("Dados do leitor atualizados com sucesso!", "success")
        return redirect(url_for("leitores"))

    cursor.execute("SELECT * FROM leitores WHERE id = ?", (id,))
    leitor = cursor.fetchone()

    conexao.close()

    return render_template("editar_leitor.html", leitor=leitor)


@app.route("/registrar_emprestimo", methods=["GET", "POST"])
def registrar_emprestimo():
    conexao = conectar_banco()
    cursor = conexao.cursor()
    selected_leitor = request.args.get("leitor_id")
    selected_livro = request.args.get("livro_id")

    if request.method == "POST":
        leitor_id = request.form["leitor_id"]
        livro_id = request.form["livro_id"]
        data_validade = request.form["data_validade"]

        cursor.execute("SELECT estoque FROM livros WHERE id = ?", (livro_id,))
        livro = cursor.fetchone()

        if not livro:
            flash("Livro não encontrado.", "danger")
        elif livro["estoque"] <= 0:
            flash("Não há estoque disponível para este livro.", "danger")
        else:
            cursor.execute("""
                INSERT INTO emprestimos (leitor_id, livro_id, data_validade, status)
                VALUES (?, ?, ?, 'Pendente')
            """, (leitor_id, livro_id, data_validade))

            cursor.execute("""
                UPDATE livros
                SET estoque = estoque - 1
                WHERE id = ?
            """, (livro_id,))

            conexao.commit()
            flash("Empréstimo registrado com sucesso.", "success")
            conexao.close()
            return redirect(url_for("emprestimos"))

    cursor.execute("SELECT * FROM leitores")
    leitores = cursor.fetchall()

    cursor.execute("SELECT * FROM livros WHERE estoque > 0")
    livros = cursor.fetchall()

    conexao.close()

    return render_template(
        "emprestimo.html",
        leitores=leitores,
        livros=livros,
        selected_leitor=selected_leitor,
        selected_livro=selected_livro
    )


@app.route("/emprestimos")
def emprestimos():
    busca = request.args.get("busca", "").strip()
    status_filtro = request.args.get("status", "todos")
    conexao = conectar_banco()
    cursor = conexao.cursor()

    query = """
        SELECT
            emprestimos.id,
            leitores.nome AS nome_leitor,
            livros.titulo AS titulo_livro,
            livros.preco AS preco_livro,
            emprestimos.data_validade,
            emprestimos.status
        FROM emprestimos
        JOIN leitores ON emprestimos.leitor_id = leitores.id
        JOIN livros ON emprestimos.livro_id = livros.id
    """
    conditions = []
    params = []

    if busca:
        termo = f"%{busca}%"
        conditions.append("(leitores.nome LIKE ? OR leitores.email LIKE ? OR livros.titulo LIKE ?)")
        params.extend([termo, termo, termo])

    if status_filtro != "todos":
        conditions.append("emprestimos.status = ?")
        params.append(status_filtro)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY emprestimos.id DESC"
    cursor.execute(query, tuple(params))
    emprestimos = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM emprestimos")
    total = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS pendentes FROM emprestimos WHERE status = 'Pendente'")
    pendentes = cursor.fetchone()["pendentes"]
    cursor.execute("SELECT COUNT(*) AS devolvidos FROM emprestimos WHERE status = 'Devolvido'")
    devolvidos = cursor.fetchone()["devolvidos"]

    conexao.close()

    return render_template(
        "emprestimos.html",
        emprestimos=emprestimos,
        busca=busca,
        status_filtro=status_filtro,
        total=total,
        pendentes=pendentes,
        devolvidos=devolvidos
    )


@app.route("/excluir_emprestimo/<int:id>")
def excluir_emprestimo(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("SELECT status FROM emprestimos WHERE id = ?", (id,))
    emprestimo = cursor.fetchone()

    if emprestimo and emprestimo["status"] == "Devolvido":
        cursor.execute("DELETE FROM emprestimos WHERE id = ?", (id,))
        conexao.commit()
        flash("Empréstimo removido com sucesso.", "success")
    else:
        flash("Só é possível remover empréstimos já devolvidos.", "danger")

    conexao.close()
    return redirect(url_for("emprestimos"))


@app.route("/devolver/<int:id>")
def devolver(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT livro_id FROM emprestimos
        WHERE id = ?
    """, (id,))

    emprestimo = cursor.fetchone()

    if emprestimo:
        livro_id = emprestimo["livro_id"]

        cursor.execute("""
            UPDATE emprestimos
            SET status = 'Devolvido'
            WHERE id = ?
        """, (id,))

        cursor.execute("""
            UPDATE livros
            SET estoque = estoque + 1
            WHERE id = ?
        """, (livro_id,))

        conexao.commit()
        flash("Livro marcado como devolvido.", "success")

    conexao.close()

    return redirect(url_for("emprestimos"))


@app.route("/excluir_leitor/<int:id>")
def excluir_leitor(id):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM leitores WHERE id = ?", (id,))

    conexao.commit()
    conexao.close()

    return redirect(url_for("leitores"))


if __name__ == "__main__":
    criar_tabelas()
    atualizar_tabela_livros()
    atualizar_tabela_leitores()
    atualizar_tabela_emprestimos()
    app.run(debug=True)