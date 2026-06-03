from ._anvil_designer import AdminUserFormTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
from ..AdminUserFormEdit import AdminUserFormEdit


class AdminUserForm(AdminUserFormTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    self.refresh_stations()
    self.repeating_panel_1.set_event_handler("x-delete_user", self.delete_user)
    self.repeating_panel_1.set_event_handler("x-edit_user", self.edit_user)
    # Any code you write here will run before the form opens.

  def button_1_click(self, **event_args):
    new_station = {
      "title": "",
      "citrineid": "",
      "admin": False,
      "VIP": False,
      "user": False,
    }
    form = AdminUserFormEdit(item=new_station)
    save_clicked = alert(
      content=form,
      title="Добавить пользователя",
      large=True,
      buttons=[("Save", True), ("Cancel", False)],
    )
    if save_clicked:
      # print(form.item)
      anvil.server.call("add_user", new_station)

  def delete_user(self, station, **event_args):
    if confirm(f"Уверен, что хочешь удалить {station['email']}?"):
      anvil.server.call("delete_user", station)
      self.refresh_stations()

  def edit_user(self, station, **event_args):
    station_copy = dict(station)
    form = AdminUserFormEdit(item=station_copy)
    save_clicked = alert(
      content=form,
      title="Редактировать пользователя",
      large=True,
      buttons=[("Save", True), ("Cancel", False)],
    )
    if save_clicked:
      anvil.server.call("edit_user", station, station_copy)
      self.refresh_data_bindings()
    self.refresh_stations()

  def refresh_stations(self):
    self.repeating_panel_1.items = anvil.server.call("get_user_table")
