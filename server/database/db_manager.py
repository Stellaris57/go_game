from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float, JSON, Text, ForeignKey, select
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import logging
from typing import Optional, List, Dict, Any, AsyncGenerator
import asyncio

logger = logging.getLogger(__name__)

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    rating = Column(Integer, default=1000)
    country = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)

    # Статистика
    games_played = Column(Integer, default=0)
    games_won = Column(Integer, default=0)
    games_lost = Column(Integer, default=0)
    games_drawn = Column(Integer, default=0)

    # Отношения
    games_as_black = relationship("Game", foreign_keys="Game.black_player_id", back_populates="black_player")
    games_as_white = relationship("Game", foreign_keys="Game.white_player_id", back_populates="white_player")


class Game(Base):
    __tablename__ = "games"

    id = Column(String(50), primary_key=True, index=True)
    board_size = Column(Integer, default=19)
    rules = Column(String(20), default="japanese")
    handicap = Column(Integer, default=0)
    komi = Column(Float, default=6.5)

    # Игроки
    black_player_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    white_player_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Таймеры
    main_time = Column(Integer, default=1800)  # в секундах
    byo_yomi_periods = Column(Integer, default=5)
    byo_yomi_time = Column(Integer, default=30)

    # Состояние игры
    current_turn = Column(String(10), default="black")
    moves = Column(JSON, default=[])
    prisoners_black = Column(Integer, default=0)
    prisoners_white = Column(Integer, default=0)
    game_state = Column(String(20), default="waiting")  # waiting, active, finished

    # Результат
    result = Column(String(50), nullable=True)
    score_black = Column(Float, nullable=True)
    score_white = Column(Float, nullable=True)
    winner_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Метаданные
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    is_public = Column(Boolean, default=True)
    sgf_data = Column(Text, nullable=True)

    # Отношения
    black_player = relationship("User", foreign_keys=[black_player_id], back_populates="games_as_black")
    white_player = relationship("User", foreign_keys=[white_player_id], back_populates="games_as_white")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String(50), ForeignKey("games.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_system = Column(Boolean, default=False)


class DatabaseManager:
    def __init__(self, database_url: str = "sqlite+aiosqlite:///./gogame.db"):
        self.database_url = database_url
        self.engine = None
        self.async_session = None

    async def initialize(self):
        """Инициализация базы данных"""
        try:
            self.engine = create_async_engine(
                self.database_url,
                echo=True,  # Включите для отладки SQL запросов
                future=True
            )

            self.async_session = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )

            # Создание таблиц
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

            logger.info("Database initialized successfully")

        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Получение сессии базы данных (для Dependency Injection)"""
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def create_session(self) -> AsyncSession:
        """Создание новой сессии"""
        return self.async_session()

    async def close(self):
        """Закрытие соединений"""
        if self.engine:
            await self.engine.dispose()

    # ========== Методы для работы с пользователями ==========

    async def create_user(self, username: str, email: str, hashed_password: str,
                          country: Optional[str] = None) -> User:
        """Создание нового пользователя"""
        async with self.async_session() as session:
            async with session.begin():
                user = User(
                    username=username,
                    email=email,
                    hashed_password=hashed_password,
                    country=country,
                    created_at=datetime.utcnow(),
                    last_login=datetime.utcnow()
                )
                session.add(user)
            await session.commit()
            return user

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Получение пользователя по имени"""
        async with self.async_session() as session:
            stmt = select(User).where(User.username == username)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Получение пользователя по email"""
        async with self.async_session() as session:
            stmt = select(User).where(User.email == email)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Получение пользователя по ID"""
        async with self.async_session() as session:
            stmt = select(User).where(User.id == user_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def update_user_rating(self, user_id: int, new_rating: int):
        """Обновление рейтинга пользователя"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(User).where(User.id == user_id)
                result = await session.execute(stmt)
                user = result.scalar_one_or_none()
                if user:
                    user.rating = new_rating
                    await session.commit()

    async def update_user_last_login(self, user_id: int):
        """Обновление времени последнего входа"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(User).where(User.id == user_id)
                result = await session.execute(stmt)
                user = result.scalar_one_or_none()
                if user:
                    user.last_login = datetime.utcnow()
                    await session.commit()

    async def update_user_stats(self, user_id: int, won: bool = False,
                                lost: bool = False, drawn: bool = False):
        """Обновление статистики пользователя"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(User).where(User.id == user_id)
                result = await session.execute(stmt)
                user = result.scalar_one_or_none()
                if user:
                    user.games_played += 1
                    if won:
                        user.games_won += 1
                    elif lost:
                        user.games_lost += 1
                    elif drawn:
                        user.games_drawn += 1
                    await session.commit()

    # ========== Методы для работы с играми ==========

    async def create_game(self, **game_data) -> Game:
        """Создание новой игры"""
        async with self.async_session() as session:
            async with session.begin():
                game = Game(**game_data)
                session.add(game)
            await session.commit()
            return game

    async def get_game_by_id(self, game_id: str) -> Optional[Game]:
        """Получение игры по ID"""
        async with self.async_session() as session:
            stmt = select(Game).where(Game.id == game_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_active_games(self) -> List[Game]:
        """Получение активных игр"""
        async with self.async_session() as session:
            stmt = select(Game).where(Game.game_state == "active")
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def get_waiting_games(self) -> List[Game]:
        """Получение игр в ожидании"""
        async with self.async_session() as session:
            stmt = select(Game).where(Game.game_state == "waiting")
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def get_user_games(self, user_id: int) -> List[Game]:
        """Получение игр пользователя"""
        async with self.async_session() as session:
            stmt = select(Game).where(
                (Game.black_player_id == user_id) |
                (Game.white_player_id == user_id)
            ).order_by(Game.created_at.desc())
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def update_game_moves(self, game_id: str, moves: List[Dict]):
        """Обновление ходов в игре"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(Game).where(Game.id == game_id)
                result = await session.execute(stmt)
                game = result.scalar_one_or_none()
                if game:
                    game.moves = moves
                    await session.commit()

    async def update_game_state(self, game_id: str, state: str,
                                current_turn: Optional[str] = None):
        """Обновление состояния игры"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(Game).where(Game.id == game_id)
                result = await session.execute(stmt)
                game = result.scalar_one_or_none()
                if game:
                    game.game_state = state
                    if state == "active" and not game.started_at:
                        game.started_at = datetime.utcnow()
                    if state == "finished" and not game.ended_at:
                        game.ended_at = datetime.utcnow()
                    if current_turn:
                        game.current_turn = current_turn
                    await session.commit()

    async def save_game_result(self, game_id: str, **result_data):
        """Сохранение результата игры"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(Game).where(Game.id == game_id)
                result = await session.execute(stmt)
                game = result.scalar_one_or_none()
                if game:
                    for key, value in result_data.items():
                        if hasattr(game, key):
                            setattr(game, key, value)
                    game.game_state = "finished"
                    game.ended_at = datetime.utcnow()
                    await session.commit()

    # ========== Методы для работы с чатом ==========

    async def add_chat_message(self, game_id: Optional[str], user_id: int,
                               message: str, is_system: bool = False) -> ChatMessage:
        """Добавление сообщения в чат"""
        async with self.async_session() as session:
            async with session.begin():
                chat_message = ChatMessage(
                    game_id=game_id,
                    user_id=user_id,
                    message=message,
                    is_system=is_system,
                    timestamp=datetime.utcnow()
                )
                session.add(chat_message)
            await session.commit()
            return chat_message

    async def get_game_chat_messages(self, game_id: str, limit: int = 100) -> List[ChatMessage]:
        """Получение сообщений чата игры"""
        async with self.async_session() as session:
            stmt = select(ChatMessage).where(
                ChatMessage.game_id == game_id
            ).order_by(ChatMessage.timestamp.desc()).limit(limit)
            result = await session.execute(stmt)
            return list(result.scalars().all())

    # ========== Вспомогательные методы ==========

    async def get_all_users(self) -> List[User]:
        """Получение всех пользователей"""
        async with self.async_session() as session:
            stmt = select(User)
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def delete_user(self, user_id: int) -> bool:
        """Удаление пользователя"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(User).where(User.id == user_id)
                result = await session.execute(stmt)
                user = result.scalar_one_or_none()
                if user:
                    await session.delete(user)
                    await session.commit()
                    return True
                return False

    async def delete_game(self, game_id: str) -> bool:
        """Удаление игры"""
        async with self.async_session() as session:
            async with session.begin():
                stmt = select(Game).where(Game.id == game_id)
                result = await session.execute(stmt)
                game = result.scalar_one_or_none()
                if game:
                    await session.delete(game)
                    await session.commit()
                    return True
                return False


# Утилиты для тестирования
async def test_database():
    """Тестирование базы данных"""
    db = DatabaseManager("sqlite+aiosqlite:///:memory:")  # Используем in-memory базу для тестов

    try:
        await db.initialize()
        print("✅ База данных инициализирована")

        # Тест создания пользователя
        user = await db.create_user(
            username="test_user",
            email="test@example.com",
            hashed_password="hashed_password",
            country="Russia"
        )
        print(f"✅ Создан пользователь: {user.username}")

        # Тест поиска пользователя
        found_user = await db.get_user_by_username("test_user")
        print(f"✅ Найден пользователь: {found_user.username if found_user else 'Не найден'}")

        # Тест создания игры
        import uuid
        game_id = str(uuid.uuid4())
        game = await db.create_game(
            id=game_id,
            board_size=19,
            rules="japanese",
            black_player_id=user.id,
            game_state="waiting"
        )
        print(f"✅ Создана игра: {game.id}")

        # Тест поиска игры
        found_game = await db.get_game_by_id(game_id)
        print(f"✅ Найдена игра: {found_game.id if found_game else 'Не найдена'}")

        # Тест обновления игры
        await db.update_game_state(game_id, "active", "black")
        updated_game = await db.get_game_by_id(game_id)
        print(f"✅ Игра обновлена: состояние={updated_game.game_state}, ход={updated_game.current_turn}")

        print("✅ Все тесты прошли успешно!")

    except Exception as e:
        print(f"❌ Ошибка при тестировании базы данных: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await db.close()


if __name__ == "__main__":
    # Запуск тестов
    asyncio.run(test_database())