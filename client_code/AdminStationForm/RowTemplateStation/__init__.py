from ._anvil_designer import RowTemplateStationTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class RowTemplateStation(RowTemplateStationTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)

    # Any code you write here will run before the form opens.

  def button_1_click(self, **event_args):
    self.parent.raise_event('x-edit_station', station=self.item)
    

  def button_2_click(self, **event_args):
    self.parent.raise_event('x-delete_station', station=self.item)
    
