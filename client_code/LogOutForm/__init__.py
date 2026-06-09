from ._anvil_designer import LogOutFormTemplate
from anvil import *
import anvil.server

class LogOutForm(LogOutFormTemplate):
  def __init__(self, **properties):
    # Инициализация визуальных компонентов (картинки, текста, таймера)
    self.init_components(**properties)

    # Задаем стартовое количество секунд для обратного отсчета
    self.seconds_left = 3

  @handle("timer_1", "tick")
  def timer_1_tick(self, **event_args):
    self.seconds_left -= 1

    if self.seconds_left > 0:
      self.status_label.text = f"Вы успешно вышли из системы. До встречи! Автоматический возврат через {self.seconds_left} сек..."
    else:
      # Когда время вышло — полностью тушим таймер
      self.timer_1.interval = 0

      # Импортируем и инициализируем перезапуск главной формы ИС
      from ..Homepage import Homepage
      open_form(Homepage())
