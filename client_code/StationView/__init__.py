from ._anvil_designer import StationViewTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class StationView(StationViewTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    # Any code you write here will run before the form opens.
    if self.item['status1'] == "Подготовка":
      self.start_button.enabled = True
    if self.item['status2'] == "Подготовка":
      self.start_button_copy.enabled = True

  def start_button_click(self, **event_args):
    try:
      station_copy = dict(self.item)
      resp = anvil.server.call('start_session_for_station',  station_copy['id'], 1)
      if resp:
        alert("Сессия начата")
        anvil.open_form('Homepage')
      else:
        alert("Ошибка начала сессии")
    except Exception as e:
      alert(f"Не удалось начать зарядку: {e}")
    pass

  def start_button_copy_click(self, **event_args):
    """This method is called when the button is clicked"""
    try:
      station_copy = dict(self.item)
      resp = anvil.server.call('start_session_for_station',  station_copy['id'], 2)
      if resp:
        alert("Сессия начата")
        anvil.open_form('Homepage')
      else:
        alert("Ошибка начала сессии")
    except Exception as e:
      alert(f"Не удалось начать зарядку: {e}")
    pass
