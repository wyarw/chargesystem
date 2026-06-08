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
    # Установка свойств формы и привязок данных
    self.init_components(**properties)
    self.refresh_users() # Исправлено название метода

    # Настраиваем обработчики событий для строк панели (события генерируют дочерние RowTemplate)
    self.repeating_panel_1.set_event_handler("x-delete_user", self.delete_user)
    self.repeating_panel_1.set_event_handler("x-edit_user", self.edit_user)

  def button_1_click(self, **event_args):
    # ИСПРАВЛЕНО: Создаем правильную структуру полей для НОВОГО ПОЛЬЗОВАТЕЛЯ, а не станции
    new_user = {
      "email": "",
      "role": "User", # Значение роли по умолчанию
      "rfid": ""      # RFID-токен (idTag для OCPP)
    }

    # Передаем структуру в форму редактирования профиля пользователя
    form = AdminUserFormEdit(item=new_user)
    save_clicked = alert(
      content=form,
      title="Добавить нового пользователя в ИС",
      large=True,
      buttons=[("Сохранить", True), ("Отмена", False)],
    )
    if save_clicked:
      # Вызываем корректную серверную функцию создания пользователя
      anvil.server.call("add_user", new_user)
      self.refresh_users() # Сразу обновляем список на экране после добавления

  def delete_user(self, user_row, **event_args):
    # ИСПРАВЛЕНО: Переименовано в user_row, выводим понятное диалоговое окно
    if confirm(f"Вы уверены, что хотите безвозвратно удалить пользователя {user_row['email']}?"):
      anvil.server.call("delete_user", user_row)
      self.refresh_users()

  def edit_user(self, user_row, **event_args):
    # ИСПРАВЛЕНО: Клонируем строку пользователя для безопасного редактирования в буфере
    user_copy = dict(user_row)
    form = AdminUserFormEdit(item=user_copy)
    save_clicked = alert(
      content=form,
      title="Редактировать параметры пользователя",
      large=True,
      buttons=[("Сохранить", True), ("Отмена", False)],
    )
    if save_clicked:
      # Передаем на сервер оригинальную строку и обновленные данные
      anvil.server.call("edit_user", user_row, user_copy)
      self.refresh_data_bindings()
    self.refresh_users()

  def refresh_users(self):
    # ИСПРАВЛЕНО: Метод называется логично и запрашивает список пользователей для панели
    self.repeating_panel_1.items = anvil.server.call("get_user_table")
