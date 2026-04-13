from datetime import datetime
from dataclasses import dataclass, asdict
from typing import List
import json
import os
import random

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


@dataclass
class Card:
    """Модель карточки: вопрос и ответ."""
    question: str
    answer: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Card":
        return cls(question=data["question"], answer=data["answer"])


class Deck:
    """Класс для управления колодой карточек."""

    # Запасной список карточек, если файл cards.json отсутствует
    DEFAULT_CARDS = [
        {"question": "Столица Франции?", "answer": "Париж"},
        {"question": "Сколько будет 7 * 8?", "answer": "56"},
        {"question": "Столица Италии?", "answer": "Рим"},
        {"question": "Какой элемент обозначается символом O?", "answer": "Кислород"},
        {"question": "Столица Испании?", "answer": "Мадрид"},
        {"question": "Сколько континентов на Земле?", "answer": "6"},
        {"question": "Какая планета ближе всего к Солнцу?", "answer": "Меркурий"},
        {"question": "Столица Великобритании?", "answer": "Лондон"},
        {"question": "Кто написал «Евгения Онегина»?", "answer": "Пушкин"},
        {"question": "Какой океан самый большой?", "answer": "Тихий"},
    ]

    def __init__(self, cards_file: str = None):
        self._cards: List[Card] = []
        self._cards_file = cards_file or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "data", "cards.json"
        )
        self._load_cards()

    def _load_cards(self):
        """Загружает карточки из JSON-файла или использует запасной список."""
        try:
            if os.path.exists(self._cards_file):
                with open(self._cards_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._cards = [Card.from_dict(item) for item in data]
            else:
                self._cards = [Card.from_dict(item) for item in self.DEFAULT_CARDS]
        except (json.JSONDecodeError, KeyError):
            self._cards = [Card.from_dict(item) for item in self.DEFAULT_CARDS]

    @property
    def cards(self) -> List[Card]:
        return self._cards

    def to_dicts(self) -> List[dict]:
        """Возвращает список карточек в виде словарей."""
        return [card.to_dict() for card in self._cards]


class Score(db.Model):
    """Модель для хранения результатов игроков."""
    __tablename__ = "score"

    id = db.Column(db.Integer, primary_key=True)
    player_name = db.Column(db.String(20), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Score {self.player_name}: {self.points} points on {self.date}>"


class Task(db.Model):
    """Модель задачи."""
    __tablename__ = "task"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    done = db.Column(db.Boolean, default=False)
    deadline = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Task {self.title} ({'done' if self.done else 'pending'})>"

    def mark_done(self):
        """Отметить задачу как выполненную."""
        self.done = True

    def toggle_done(self):
        """Переключить статус выполнения."""
        self.done = not self.done
