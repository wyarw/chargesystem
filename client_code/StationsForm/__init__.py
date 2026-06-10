from ._anvil_designer import StationsFormTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class StationsForm(StationsFormTemplate):
  def __init__(self, role="Guest", **properties):
    self.init_components(**properties)
    self.role = role
    self.refresh_stations()

  def refresh_stations(self):
    try:
      stations = anvil.server.call_s('get_Stations_for_current_user')
      self.stations_repeating_panel.items = stations
    except Exception as e:
      alert(f"Ошибка загрузки станций: {e}")

  def button_1_click(self, **event_args):
    """This method is called when the button is clicked"""
    c = FileLoader(file_types='camera,image/*')
    if c.file != None:
      rez = anvil.server.call('my_image_classifier', c.file)
      alert(rez)

    