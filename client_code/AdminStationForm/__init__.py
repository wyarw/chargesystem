from ._anvil_designer import AdminStationFormTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
from ..AdminStationFormEdit import AdminStationFormEdit

class AdminStationForm(AdminStationFormTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    self.refresh_stations()
    self.repeating_panel_1.set_event_handler('x-delete_station', self.delete_station)
    self.repeating_panel_1.set_event_handler('x-edit_station', self.edit_station)
    # Any code you write here will run before the form opens.

  def button_1_click(self, **event_args):
    new_station = {'title':'','citrineid':'','admin':False,'VIP':False,'user':False}
    form = AdminStationFormEdit(item=new_station)
    save_clicked = alert(
      content=form,
      title="Добавить станцию",
      large=True,
      buttons=[("Save", True), ("Cancel", False)],
    )
    if save_clicked:
      #print(form.item)
      anvil.server.call('add_station', new_station)


  def delete_station(self, station, **event_args):
    if confirm(f"Уверен, что хочешь удалить {station['title']}?"):
      anvil.server.call('delete_station', station)
      self.refresh_stations()


  def edit_station(self, station, **event_args):
    station_copy = dict(station)
    form = AdminStationFormEdit(item=station_copy)
    save_clicked = alert(
      content=form,
      title="Редактировать станцию",
      large=True,
      buttons=[("Save", True), ("Cancel", False)],
    )
    if save_clicked:
      anvil.server.call('edit_station', station, station_copy)
      self.refresh_data_bindings()
    self.refresh_stations()

  def refresh_stations(self):
    self.repeating_panel_1.items = app_tables.anvilstations.search(tables.order_by("id", ascending=True))