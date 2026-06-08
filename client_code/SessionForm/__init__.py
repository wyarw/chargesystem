from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
  
    self.refresh_session()

  def refresh_session(self):
    try:
      # Запрашиваем с бэкенда список всех активных транзакций
      data_list = anvil.server.call('get_active_transactions')
      
      if not data_list:
        self.info_label.text = "Активных сессий нет"
        self.stop_button.enabled = False
        return
        
      # Если бэкенд возвращает одну строку вместо списка, принудительно оборачиваем её в список
      if isinstance(data_list, dict):
        data_list = [data_list]
        
      full_text = ""
      for idx, data in enumerate(data_list):
        full_text += (
          f"=== СЕССИЯ №{idx + 1} ===\n"
          f"Начата: {data['startTime']}\n"
          f"Станция: {data['stationId']}\n"
          f"Коннектор: {data['connectorId']}\n"
          f"Энергия: {data['totalKwh']} кВт·ч\n\n"
        )
      
      self.info_label.text = full_text
      self.stop_button.enabled = True
      
      self.current_session_id = data_list[0]['id']
      self.current_station_id = data_list[0]['stationId']
      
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
        anvil.open_form('Homepage')
      else:
        alert("Произошла ошибка остановки")
      
    except Exception as e:
      alert(f"Ошибка остановки: {e}")
    pass
