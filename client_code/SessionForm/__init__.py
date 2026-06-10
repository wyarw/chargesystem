from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_session()

  def refresh_session(self):
    try:
      data_list = anvil.server.call('get_active_transactions')

      if not data_list:
        self.info_label.text = "Активных сессий нет"
        self.stop_button.enabled = False
        return

      if isinstance(data_list, dict):
        data_list = [data_list]

      full_text = ""
      for idx, data in enumerate(data_list):
        # Безопасно вытаскиваем поля через .get(), чтобы ключ 'transactionId' больше не падал, если он пустой
        full_text += (
          f"=== СЕССИЯ №{idx + 1} ===\n"
          f"Начата: {data.get('startTime', 'Неизвестно')}\n"
          f"Станция: {data.get('stationId', 'Неизвестно')}\n"
          f"Коннектор: {data.get('connectorId', 'Неизвестно')}\n"
          f"Энергия: {data.get('totalKwh', 0)} кВт·ч\n\n"
        )

      self.info_label.text = full_text
      self.stop_button.enabled = True

      # Забираем первую активную сессию
      active_session = data_list[0]

      # Подстраховка: берем transactionId (24). Если он пустой, берем id (87), чтобы кнопка сработала
      self.current_session_id = active_session.get('transactionId') or active_session.get('id')
      self.current_station_id = active_session.get('stationId')

    except Exception as e:
      alert(f"Ошибка получения текущей сессии: {e}")

  def stop_button_click(self, **event_args):
    try:
      if not getattr(self, 'current_session_id', None):
        alert("Нет активной сессии")
        return

      data = anvil.server.call('stop_session_for_station', self.current_station_id, self.current_session_id)

      if data:
        alert("Сессия остановлена")
        from ..Homepage import Homepage
        open_form(Homepage())
      else:
        alert("Произошла ошибка остановки. Станция отклонила запрос (Rejected).")

    except Exception as e:
      alert(f"Ошибка остановки: {e}")
