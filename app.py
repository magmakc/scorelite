import os
import re
import string
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, session, request, flash
from models import db, Score, Deck, Task
from forms import NameForm, AnswerForm, TaskForm

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(
    app.instance_path, "flashcards.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Инициализация БД
db.init_app(app)

# Создаём директории instance и data, если их нет
os.makedirs(app.instance_path, exist_ok=True)
os.makedirs(os.path.join(app.root_path, "data"), exist_ok=True)

with app.app_context():
    db.create_all()


@app.context_processor
def inject_today():
    """Делает переменную `today` доступной во всех шаблонах."""
    from datetime import date
    return {"today": date.today()}


def normalize_answer(text: str) -> str:
    """Нормализует ответ: нижний регистр, удаление пробелов и пунктуации."""
    text = text.strip().lower()
    # Удаляем все знаки препинания
    text = text.translate(str.maketrans("", "", string.punctuation))
    # Удаляем множественные пробелы
    text = re.sub(r"\s+", " ", text)
    return text


@app.route("/", methods=["GET", "POST"])
def index():
    """Главная страница: ввод имени и таблица рекордов."""
    form = NameForm()

    # Обрабатываем ввод имени
    if form.validate_on_submit():
        raw_name = form.username.data.strip()
        if not raw_name:
            session["player_name"] = "Гость"
        else:
            session["player_name"] = raw_name[:20]
        return redirect(url_for("study"))

    # Если форма не валидна, используем имя "Гость"
    if form.is_submitted() and not form.validate():
        session["player_name"] = "Гость"

    # Получаем топ-10 рекордов
    top_scores = Score.query.order_by(
        Score.points.desc(),
        Score.date.asc()
    ).limit(10).all()

    return render_template("index.html", form=form, top_scores=top_scores)


@app.route("/study", methods=["GET", "POST"])
def study():
    """Режим обучения: показ карточек и проверка ответов."""
    # Проверяем, есть ли имя в сессии
    if "player_name" not in session:
        return redirect(url_for("index"))

    # Инициализируем сессию обучения, если ещё не начата
    if "cards" not in session:
        deck = Deck()
        session["cards"] = deck.to_dicts()
        session["current_index"] = 0
        session["score"] = 0

    form = AnswerForm()
    cards = session["cards"]
    current_index = session.get("current_index", 0)
    score = session.get("score", 0)

    # Если карточки закончились — завершаем сессию
    if current_index >= len(cards):
        return redirect(url_for("result"))

    current_card = cards[current_index]
    feedback = None

    if form.validate_on_submit():
        user_answer = normalize_answer(form.answer.data)
        correct_answer = normalize_answer(current_card["answer"])

        if user_answer == correct_answer:
            session["score"] = score + 1
            feedback = {"type": "success", "message": "Верно!"}
        else:
            feedback = {
                "type": "danger",
                "message": f"Неверно. Правильный ответ: {current_card['answer']}"
            }

        # Переходим к следующей карточке
        session["current_index"] = current_index + 1
        # Переадресуем, чтобы сбросить форму и показать следующую карточку
        return redirect(url_for("study"))

    return render_template(
        "study.html",
        form=form,
        card=current_card,
        current_index=current_index,
        total_cards=len(cards),
        score=score,
        feedback=feedback
    )


@app.route("/result")
def result():
    """Страница итогов сессии."""
    if "player_name" not in session or "cards" not in session:
        return redirect(url_for("index"))

    score = session.get("score", 0)
    total = len(session["cards"])

    # Сохраняем результат в БД
    new_score = Score(
        player_name=session["player_name"],
        points=score
    )
    db.session.add(new_score)
    db.session.commit()

    # Очищаем сессию обучения
    session.pop("cards", None)
    session.pop("current_index", None)
    session.pop("score", None)

    return render_template("result.html", score=score, total=total)


# ==================== TODO МАРШРУТЫ ====================

@app.route("/todo")
def todo_list():
    """Страница 1: список всех задач с чекбоксами."""
    # Сортируем: сначала невыполненные, затем по дате создания
    tasks = Task.query.order_by(Task.done.asc(), Task.created_at.desc()).all()
    return render_template("todo_list.html", tasks=tasks)


@app.route("/todo/add", methods=["GET", "POST"])
def todo_add():
    """Страница 2: добавление новой задачи."""
    form = TaskForm()
    if form.validate_on_submit():
        task = Task(
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            deadline=form.deadline.data
        )
        db.session.add(task)
        db.session.commit()
        flash("Задача успешно добавлена!", "success")
        return redirect(url_for("todo_list"))
    return render_template("todo_add.html", form=form)


@app.route("/todo/<int:task_id>")
def todo_detail(task_id):
    """Страница 3: детали задачи."""
    task = Task.query.get_or_404(task_id)
    return render_template("todo_detail.html", task=task)


@app.route("/todo/<int:task_id>/toggle", methods=["POST"])
def todo_toggle(task_id):
    """Переключить статус задачи (выполнено / не выполнено)."""
    task = Task.query.get_or_404(task_id)
    task.toggle_done()
    db.session.commit()
    return redirect(url_for("todo_detail", task_id=task_id))


@app.route("/todo/<int:task_id>/delete", methods=["POST"])
def todo_delete(task_id):
    """Удалить задачу."""
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    flash("Задача удалена", "info")
    return redirect(url_for("todo_list"))


@app.route("/todo/<int:task_id>/done", methods=["POST"])
def todo_mark_done(task_id):
    """Отметить задачу как выполненную."""
    task = Task.query.get_or_404(task_id)
    task.mark_done()
    db.session.commit()
    flash("Задача выполнена!", "success")
    return redirect(url_for("todo_detail", task_id=task_id))


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
