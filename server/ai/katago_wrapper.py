"""
Обертка для ИИ KataGo
"""

import subprocess
import json
import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import tempfile
import os

logger = logging.getLogger(__name__)


class KataGoWrapper:
    """Обертка для взаимодействия с KataGo"""

    def __init__(self, config_path: str = None, model_path: str = None):
        self.config_path = config_path or self.get_default_config_path()
        self.model_path = model_path or self.get_default_model_path()
        self.process = None
        self.is_running = False

    def get_default_config_path(self) -> str:
        """Получение пути к конфигурации по умолчанию"""
        # Пробуем найти в стандартных местах
        possible_paths = [
            "/usr/share/katago/configs/gtp_custom.cfg",
            "/usr/local/share/katago/configs/gtp_custom.cfg",
            "katago/configs/gtp_custom.cfg",
            "config/katago.cfg"
        ]

        for path in possible_paths:
            if Path(path).exists():
                return path

        # Создаем конфигурацию по умолчанию
        return self.create_default_config()

    def get_default_model_path(self) -> str:
        """Получение пути к модели по умолчанию"""
        possible_paths = [
            "/usr/share/katago/models/g170e-b15c192-s1672170752-d466197061.bin.gz",
            "/usr/local/share/katago/models/g170e-b15c192-s1672170752-d466197061.bin.gz",
            "katago/models/g170e-b15c192-s1672170752-d466197061.bin.gz",
            "models/kata.bin.gz"
        ]

        for path in possible_paths:
            if Path(path).exists():
                return path

        return ""

    def create_default_config(self) -> str:
        """Создание конфигурации по умолчанию"""
        config_content = """
# Конфигурация KataGo для Го

# Модель
model = {MODEL_PATH}
# Использовать GPU если доступно
useGPU = true
# Максимальное использование памяти GPU в MB
maxGPUMem = 2000
# Количество потоков для CPU
numThreads = 4
# Размер пакета для нейросети
nnBatchSize = 8

# Поиск MCTS
maxVisits = 100
# Время на ход в секундах
maxTime = 30
# Максимальное количество симуляций
maxPlayouts = 1000
# Коэффициент исследования
cpuctExploration = 1.0
cpuctExplorationLog = 0.45
# Коэффициент FPU
fpuReductionMax = 0.2
# Вес для корневого узла
rootFpuReductionMax = 0.1
# Использовать виртуальные потери
useNoise = true
# Температура
temperature = 1.0
# Адаптация температуры
temperatureEarly = 1.0
temperatureMid = 1.0
temperatureEnd = 0.1

# Правила
rules = japanese
# Размер доски (будет переопределен)
boardSize = 19
# Коми
komi = 6.5
# Разрешить суицидальные ходы
allowSuicide = false
# Разрешить самозахват
allowSelfCapture = false
# Разрешить многократные ко
allowMultipleKo = false
"""

        # Создаем временный файл конфигурации
        temp_dir = tempfile.gettempdir()
        config_path = os.path.join(temp_dir, "katago_default.cfg")

        with open(config_path, 'w') as f:
            f.write(config_content)

        return config_path

    async def start(self):
        """Запуск процесса KataGo"""
        if self.is_running:
            return True

        try:
            # Проверяем существование файлов
            if not Path(self.config_path).exists():
                logger.error(f"Config file not found: {self.config_path}")
                return False

            if not Path(self.model_path).exists():
                logger.error(f"Model file not found: {self.model_path}")
                return False

            # Запускаем процесс
            cmd = [
                "katago", "gtp",
                "-config", self.config_path,
                "-model", self.model_path
            ]

            self.process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            self.is_running = True
            logger.info("KataGo process started")

            # Проверяем, что процесс запустился
            await asyncio.sleep(2)

            # Отправляем тестовую команду
            success = await self.send_command("version")
            if not success:
                logger.error("KataGo failed to respond")
                await self.stop()
                return False

            return True

        except Exception as e:
            logger.error(f"Error starting KataGo: {e}")
            return False

    async def stop(self):
        """Остановка процесса KataGo"""
        if self.process and self.is_running:
            try:
                # Отправляем команду выхода
                await self.send_command("quit")

                # Ждем завершения процесса
                await self.process.wait()
                self.process = None
                self.is_running = False
                logger.info("KataGo process stopped")

            except Exception as e:
                logger.error(f"Error stopping KataGo: {e}")

    async def send_command(self, command: str) -> Optional[str]:
        """Отправка команды GTP и получение ответа"""
        if not self.is_running or not self.process:
            logger.error("KataGo is not running")
            return None

        try:
            # Отправляем команду
            full_command = f"{command}\n"
            self.process.stdin.write(full_command.encode())
            await self.process.stdin.drain()

            # Читаем ответ
            response = await self.process.stdout.readline()
            return response.decode().strip()

        except Exception as e:
            logger.error(f"Error sending command to KataGo: {e}")
            return None

    async def analyze_position(self, board_state: List[List[int]],
                               moves: List[Tuple[int, int, str]],
                               board_size: int = 19,
                               komi: float = 6.5,
                               max_visits: int = 100,
                               max_time: float = 10.0) -> Dict[str, Any]:
        """Анализ позиции"""
        try:
            # Устанавливаем размер доски и коми
            await self.send_command(f"boardsize {board_size}")
            await self.send_command(f"komi {komi}")

            # Очищаем доску
            await self.send_command("clear_board")

            # Восстанавливаем позицию из ходов
            for move in moves:
                x, y, color = move
                if x >= 0 and y >= 0:  # Игнорируем пас
                    coord = self.coord_to_gtp(x, y, board_size)
                    await self.send_command(f"play {color} {coord}")

            # Запускаем анализ
            analysis_cmd = f"kata-analyze maxmoves 5 maxvisits {max_visits}"
            if max_time > 0:
                analysis_cmd += f" maxtime {max_time}"

            response = await self.send_command(analysis_cmd)

            # Парсим ответ
            if response and response.startswith("="):
                analysis_data = self.parse_analysis_response(response)
                return analysis_data
            else:
                logger.error(f"Invalid analysis response: {response}")
                return {}

        except Exception as e:
            logger.error(f"Error analyzing position: {e}")
            return {}

    async def get_best_move(self, board_state: List[List[int]],
                            moves: List[Tuple[int, int, str]],
                            board_size: int = 19,
                            komi: float = 6.5,
                            max_time: float = 30.0,
                            max_visits: int = 1000) -> Optional[Tuple[int, int, float]]:
        """Получение лучшего хода от KataGo"""
        try:
            # Устанавливаем размер доски и коми
            await self.send_command(f"boardsize {board_size}")
            await self.send_command(f"komi {komi}")

            # Очищаем доску
            await self.send_command("clear_board")

            # Восстанавливаем позицию из ходов
            for move in moves:
                x, y, color = move
                if x >= 0 and y >= 0:  # Игнорируем пас
                    coord = self.coord_to_gtp(x, y, board_size)
                    await self.send_command(f"play {color} {coord}")

            # Запрашиваем лучший ход
            genmove_cmd = f"genmove {moves[-1][2] if moves else 'b'}"
            if max_time > 0:
                genmove_cmd += f" maxtime {max_time}"
            if max_visits > 0:
                genmove_cmd += f" maxvisits {max_visits}"

            response = await self.send_command(genmove_cmd)

            if response and response.startswith("="):
                # Извлекаем координаты из ответа
                move_str = response[2:].strip()

                if move_str.lower() == "pass":
                    return (-1, -1, 0.0)  # Пас

                # Парсим координаты
                x, y = self.gtp_to_coord(move_str, board_size)

                # Получаем оценку позиции
                score = await self.get_position_score()

                return (x, y, score)
            else:
                logger.error(f"Invalid genmove response: {response}")
                return None

        except Exception as e:
            logger.error(f"Error getting best move: {e}")
            return None

    async def get_position_score(self) -> float:
        """Получение оценки текущей позиции"""
        try:
            response = await self.send_command("final_score")
            if response and response.startswith("="):
                score_str = response[2:].strip()

                # Парсим оценку
                if score_str.startswith("B+"):
                    return float(score_str[2:])
                elif score_str.startswith("W+"):
                    return -float(score_str[2:])
                elif score_str == "0" or score_str.lower() == "draw":
                    return 0.0

            return 0.0

        except Exception as e:
            logger.error(f"Error getting position score: {e}")
            return 0.0

    def coord_to_gtp(self, x: int, y: int, board_size: int) -> str:
        """Преобразование координат в формат GTP"""
        # GTP использует буквы a-t (без i) для столбцов
        # и числа для строк (1-19)
        letters = "abcdefghjklmnopqrst"  # без i
        col = letters[x]
        row = board_size - y
        return f"{col}{row}"

    def gtp_to_coord(self, gtp_coord: str, board_size: int) -> Tuple[int, int]:
        """Преобразование координат из формата GTP"""
        letters = "abcdefghjklmnopqrst"
        col_char = gtp_coord[0].lower()
        row_str = gtp_coord[1:]

        x = letters.index(col_char)
        y = board_size - int(row_str)

        return (x, y)

    def parse_analysis_response(self, response: str) -> Dict[str, Any]:
        """Парсинг ответа анализа"""
        # Пример ответа:
        # = info move D4 visits 38 winrate 52.3% scoreLead 1.2 prior 0.12 lcb 51.1 ucb 53.5 order 0 pv D4 Q16 D17 ...

        analysis = {
            "moves": [],
            "winrate": 0.0,
            "score_lead": 0.0
        }

        lines = response.split('\n')
        for line in lines:
            if line.startswith("info"):
                parts = line.split()
                move_info = {}

                for i in range(len(parts)):
                    if parts[i] == "move":
                        move_info["move"] = parts[i + 1]
                    elif parts[i] == "visits":
                        move_info["visits"] = int(parts[i + 1])
                    elif parts[i] == "winrate":
                        move_info["winrate"] = float(parts[i + 1].rstrip('%'))
                    elif parts[i] == "scoreLead":
                        move_info["score_lead"] = float(parts[i + 1])
                    elif parts[i] == "prior":
                        move_info["prior"] = float(parts[i + 1])

                if move_info:
                    analysis["moves"].append(move_info)

        # Сортируем ходы по количеству посещений
        analysis["moves"].sort(key=lambda x: x.get("visits", 0), reverse=True)

        if analysis["moves"]:
            analysis["winrate"] = analysis["moves"][0].get("winrate", 0)
            analysis["score_lead"] = analysis["moves"][0].get("score_lead", 0)

        return analysis

    async def set_difficulty(self, level: str):
        """Установка уровня сложности"""
        # Настройки для разных уровней сложности
        difficulty_settings = {
            "beginner": {
                "maxVisits": 50,
                "maxTime": 5,
                "temperature": 1.5
            },
            "intermediate": {
                "maxVisits": 200,
                "maxTime": 15,
                "temperature": 1.0
            },
            "advanced": {
                "maxVisits": 500,
                "maxTime": 30,
                "temperature": 0.7
            },
            "expert": {
                "maxVisits": 1000,
                "maxTime": 60,
                "temperature": 0.3
            },
            "master": {
                "maxVisits": 3000,
                "maxTime": 120,
                "temperature": 0.1
            }
        }

        settings = difficulty_settings.get(level, difficulty_settings["intermediate"])

        # Применяем настройки
        for key, value in settings.items():
            await self.send_command(f"setoption name {key} value {value}")


class KataGoManager:
    """Менеджер для управления несколькими экземплярами KataGo"""

    def __init__(self):
        self.instances = {}
        self.configs = self.load_configs()

    def load_configs(self) -> Dict[str, Dict]:
        """Загрузка конфигураций для разных уровней"""
        return {
            "beginner": {
                "max_visits": 50,
                "max_time": 5,
                "use_gpu": False
            },
            "intermediate": {
                "max_visits": 200,
                "max_time": 15,
                "use_gpu": True
            },
            "advanced": {
                "max_visits": 500,
                "max_time": 30,
                "use_gpu": True
            },
            "expert": {
                "max_visits": 1000,
                "max_time": 60,
                "use_gpu": True
            },
            "master": {
                "max_visits": 3000,
                "max_time": 120,
                "use_gpu": True
            }
        }

    async def get_instance(self, difficulty: str = "intermediate") -> KataGoWrapper:
        """Получение экземпляра KataGo для заданного уровня сложности"""
        if difficulty not in self.instances:
            config = self.configs.get(difficulty, self.configs["intermediate"])

            instance = KataGoWrapper()
            if not await instance.start():
                raise Exception(f"Failed to start KataGo instance for difficulty {difficulty}")

            # Применяем настройки сложности
            await instance.set_difficulty(difficulty)

            self.instances[difficulty] = instance

        return self.instances[difficulty]

    async def cleanup(self):
        """Очистка всех экземпляров"""
        for difficulty, instance in self.instances.items():
            try:
                await instance.stop()
            except Exception as e:
                logger.error(f"Error stopping KataGo instance {difficulty}: {e}")

        self.instances.clear()