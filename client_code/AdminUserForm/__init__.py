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
    
    self.init_components(**properties)
    self.refresh_users() 

    self.repeating_panel_1.set_event_handler("x-delete_user", self.delete_user)
    self.repeating_panel_1.set_event_handler("x-edit_user", self.edit_user)

  def button_1_click(self, **event_args):
    new_user = {
      "email": "",
      "role": "User", 
      "rfid": ""     
    }

    form = AdminUserFormEdit(item=new_user)
    save_clicked = alert(
      content=form,
      title="Добавить нового пользователя в ИС",
      large=True,
      buttons=[("Сохранить", True), ("Отмена", False)],
    )
    if save_clicked:
      anvil.server.call("add_user", new_user)
      self.refresh_users() 

  def delete_user(self, user_row, **event_args):
    if confirm(f"Вы уверены, что хотите безвозвратно удалить пользователя {user_row['email']}?"):
      anvil.server.call("delete_user", user_row)
      self.refresh_users()

  def edit_user(self, user_row, **event_args):
    user_copy = dict(user_row)
    form = AdminUserFormEdit(item=user_copy)
    save_clicked = alert(
      content=form,
      title="Редактировать параметры пользователя",
      large=True,
      buttons=[("Сохранить", True), ("Отмена", False)],
    )
    if save_clicked:
      anvil.server.call("edit_user", user_row, user_copy)
      self.refresh_data_bindings()
    self.refresh_users()

  def refresh_users(self):
    self.repeating_panel_1.items = anvil.server.call("get_user_table")
