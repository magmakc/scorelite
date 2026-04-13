from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField, DateField, BooleanField
from wtforms.validators import DataRequired, Length, Regexp, Optional


class NameForm(FlaskForm):
    """Форма для ввода имени игрока."""
    username = StringField(
        "Ваше имя",
        validators=[
            Optional(),  # Разрешаем пустое поле, обработаем в маршруте
            Length(min=1, max=20, message="Имя должно быть от 1 до 20 символов"),
            Regexp(
                regex=r'^[A-Za-zА-Яа-яЁё0-9_]+$',
                message="Имя может содержать только буквы, цифры и знак подчёркивания"
            ),
        ],
        render_kw={"placeholder": "Введите имя", "autocomplete": "off"}
    )
    submit = SubmitField("Начать обучение")


class AnswerForm(FlaskForm):
    """Форма для ввода ответа на карточке."""
    answer = StringField(
        "Ваш ответ",
        validators=[DataRequired(message="Введите ответ")],
        render_kw={"placeholder": "Введите ответ", "autocomplete": "off"}
    )
    submit = SubmitField("Проверить")


class TaskForm(FlaskForm):
    """Форма для создания/редактирования задачи."""
    title = StringField(
        "Название задачи",
        validators=[
            DataRequired(message="Введите название задачи"),
            Length(max=100, message="Максимум 100 символов")
        ],
        render_kw={"placeholder": "Что нужно сделать?", "autocomplete": "off"}
    )
    description = TextAreaField(
        "Описание",
        validators=[Optional()],
        render_kw={"placeholder": "Подробности (необязательно)", "rows": 4}
    )
    deadline = DateField(
        "Дедлайн",
        validators=[Optional()],
        format="%Y-%m-%d",
        render_kw={"type": "date"}
    )
    submit = SubmitField("Сохранить задачу")
