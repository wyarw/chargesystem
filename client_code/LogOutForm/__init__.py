from ._anvil_designer import LogOutFormTemplate
from anvil import *
import anvil.server

class LogOutForm(LogOutFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    self.seconds_left = 3

  @handle("timer_1", "tick")
  def timer_1_tick(self, **event_args):
    self.seconds_left -= 1

    if self.seconds_left > 0:
      self.label_2.text = f"Автоматический возврат через {self.seconds_left} сек..."
    else:
      # Время вышло — полностью тушим таймер
      self.timer_1.interval = 0

      # ИСПРАВЛЕНО: Полностью очищаем задний фон, чтобы робот и текст не висели под окном логина
      self.label_1.visible = False
      self.image_1.visible = False
      self.label_2.visible = False

      # Перезапускаем главную форму авторизации
      from ..Homepage import Homepage
      open_form(Homepage())
