"""
Асинхронный воркер для PyQt5
"""

from PyQt5.QtCore import QThread, pyqtSignal
import asyncio
import traceback


class AsyncTaskWorker(QThread):
    """Воркер для выполнения асинхронных задач в отдельном потоке"""

    task_completed = pyqtSignal(object)
    task_error = pyqtSignal(str)
    task_finished = pyqtSignal()

    def __init__(self, coroutine_func, *args, **kwargs):
        super().__init__()
        self.coroutine_func = coroutine_func
        self.args = args
        self.kwargs = kwargs
        self._running = True
        self._loop = None

    def run(self):
        """Запуск асинхронной задачи"""
        try:
            # Создаем новый event loop для этого потока
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)

            # Выполняем корутину
            coroutine = self.coroutine_func(*self.args, **self.kwargs)
            result = self._loop.run_until_complete(coroutine)
            if self._running:
                self.task_completed.emit(result)

        except Exception as e:
            if self._running:
                error_msg = f"{str(e)}\n\n{traceback.format_exc()}"
                self.task_error.emit(error_msg)
        finally:
            if self._running:
                self.task_finished.emit()
            if self._loop and not self._loop.is_closed():
                self._loop.close()

    def stop(self):
        """Остановка потока"""
        self._running = False
        if self._loop and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        self.quit()
        if not self.wait(1000):  # Ждем 1 секунду для завершения
            self.terminate()


class SyncWorker(QThread):
    """Воркер для выполнения синхронных задач"""

    task_completed = pyqtSignal(object)
    task_error = pyqtSignal(str)
    task_finished = pyqtSignal()

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self._running = True

    def run(self):
        """Запуск синхронной задачи"""
        try:
            if self._running:
                result = self.func(*self.args, **self.kwargs)
                if self._running:
                    self.task_completed.emit(result)
        except Exception as e:
            if self._running:
                error_msg = f"{str(e)}\n\n{traceback.format_exc()}"
                self.task_error.emit(error_msg)
        finally:
            if self._running:
                self.task_finished.emit()

    def stop(self):
        """Остановка потока"""
        self._running = False
        self.quit()
        if not self.wait(1000):
            self.terminate()