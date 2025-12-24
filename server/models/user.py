"""
Модель пользователя
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from typing import Optional

Base = declarative_base()


class User(Base):
    """Модель пользователя"""

    __tablename__ = "users"

    # Основная информация
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)

    # Профиль
    display_name = Column(String(50), nullable=True)
    avatar_url = Column(String(200), nullable=True)
    country = Column(String(50), nullable=True)
    bio = Column(Text, nullable=True)

    # Рейтинг и статистика
    rating = Column(Integer, default=1000)  # ELO рейтинг
    rating_provisional = Column(Boolean, default=True)  # Предварительный рейтинг
    games_played = Column(Integer, default=0)
    games_won = Column(Integer, default=0)
    games_lost = Column(Integer, default=0)
    games_drawn = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)

    # Рейтинги по разным форматам
    rating_19x19 = Column(Integer, default=1000)
    rating_13x13 = Column(Integer, default=1000)
    rating_9x9 = Column(Integer, default=1000)

    # Ранг (в кю/данах)
    rank = Column(String(10), nullable=True)  # Например: "5k", "1d"

    # Статистика по времени
    total_play_time = Column(Integer, default=0)  # В секундах
    average_game_time = Column(Integer, default=0)

    # Настройки
    theme = Column(String(20), default="dark")
    language = Column(String(10), default="ru")
    board_theme = Column(String(20), default="classic")
    stone_texture = Column(String(20), default="glass")
    enable_sounds = Column(Boolean, default=True)
    enable_animations = Column(Boolean, default=True)

    # Статус
    is_online = Column(Boolean, default=False)
    is_playing = Column(Boolean, default=False)
    last_online = Column(DateTime, nullable=True)

    # Системные поля
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    verification_token = Column(String(100), nullable=True)

    # Достижения и награды
    achievements = Column(Text, nullable=True)  # JSON список достижений
    level = Column(Integer, default=1)
    experience = Column(Integer, default=0)

    # Социальные
    friends_count = Column(Integer, default=0)
    followers_count = Column(Integer, default=0)
    following_count = Column(Integer, default=0)

    def to_dict(self, include_sensitive: bool = False) -> dict:
        """Преобразование в словарь"""
        data = {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name or self.username,
            "avatar_url": self.avatar_url,
            "country": self.country,
            "bio": self.bio,

            # Рейтинг и статистика
            "rating": self.rating,
            "rating_provisional": self.rating_provisional,
            "games_played": self.games_played,
            "games_won": self.games_won,
            "games_lost": self.games_lost,
            "games_drawn": self.games_drawn,
            "win_rate": self.win_rate,

            "rating_19x19": self.rating_19x19,
            "rating_13x13": self.rating_13x13,
            "rating_9x9": self.rating_9x9,
            "rank": self.rank,

            # Статус
            "is_online": self.is_online,
            "is_playing": self.is_playing,
            "last_online": self.last_online.isoformat() if self.last_online else None,

            # Системные
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_active": self.is_active,
            "is_verified": self.is_verified,

            # Достижения
            "level": self.level,
            "experience": self.experience,
            "achievements": self.achievements,

            # Социальные
            "friends_count": self.friends_count,
            "followers_count": self.followers_count,
            "following_count": self.following_count
        }

        if include_sensitive:
            data.update({
                "email": self.email,
                "verification_token": self.verification_token
            })

        return data

    def update_stats(self, won: bool = False, lost: bool = False,
                     drawn: bool = False, play_time: int = 0):
        """Обновление статистики после игры"""
        self.games_played += 1

        if won:
            self.games_won += 1
        elif lost:
            self.games_lost += 1
        elif drawn:
            self.games_drawn += 1

        if self.games_played > 0:
            self.win_rate = (self.games_won / self.games_played) * 100

        self.total_play_time += play_time
        if self.games_played > 0:
            self.average_game_time = self.total_play_time // self.games_played

        self.updated_at = datetime.utcnow()

    def calculate_rank(self) -> str:
        """Расчет ранга на основе рейтинга"""
        rating = self.rating

        if rating >= 3000:
            return "9p"  # 9 дан профессионал
        elif rating >= 2800:
            return "8p"
        elif rating >= 2600:
            return "7p"
        elif rating >= 2400:
            return "6p"
        elif rating >= 2200:
            return "5p"
        elif rating >= 2000:
            return "1p"  # 1 дан профессионал
        elif rating >= 1900:
            return "7d"  # 7 дан
        elif rating >= 1800:
            return "6d"
        elif rating >= 1700:
            return "5d"
        elif rating >= 1600:
            return "4d"
        elif rating >= 1500:
            return "3d"
        elif rating >= 1400:
            return "2d"
        elif rating >= 1300:
            return "1d"  # 1 дан
        elif rating >= 1200:
            return "1k"  # 1 кю
        elif rating >= 1100:
            return "2k"
        elif rating >= 1000:
            return "3k"
        elif rating >= 900:
            return "4k"
        elif rating >= 800:
            return "5k"
        elif rating >= 700:
            return "6k"
        elif rating >= 600:
            return "7k"
        elif rating >= 500:
            return "8k"
        elif rating >= 400:
            return "9k"
        elif rating >= 300:
            return "10k"
        elif rating >= 200:
            return "11k"
        elif rating >= 100:
            return "12k"
        elif rating >= 0:
            return "13k"
        else:
            return "14k"  # Начинающий

    def update_rank(self):
        """Обновление ранга на основе рейтинга"""
        self.rank = self.calculate_rank()

    def can_play_ranked(self) -> bool:
        """Может ли пользователь играть в рейтинговые игры"""
        return self.games_played >= 10 and not self.rating_provisional

    def get_achievement_progress(self) -> dict:
        """Получение прогресса по достижениям"""
        # Здесь должна быть логика расчета прогресса
        return {}