from ._anvil_designer import ItemTemplateUserTemplate
from anvil import *
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.users


class ItemTemplateUser(ItemTemplateUserTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    # Получаем список абсолютно всех компонентов, которые лежат в этой строке
    # Они пойдут по порядку: [label_1, label_2, label_3]
    all_labels = self.get_components()

    # Проверяем, что на форме действительно есть хотя бы 2 компонента
    if len(all_labels) >= 2:
      all_labels[0].text = self.item.get("data", "Нет даты")
      all_labels[1].text = f"{self.item.get('kwt', '0')} кВт"

    # Логика для третьей колонки (Водитель)
    current_user = anvil.users.get_user()

    # Проверяем, есть ли третья колонка в интерфейсе
    if len(all_labels) >= 3:
      label_3 = all_labels[2]

      # Если зашел Админ и сервер прислал данные о пользователе
      if current_user and current_user["role"] == "Admin" and "user" in self.item:
        label_3.text = f"Водитель: {self.item['user']}"
        label_3.visible = True  # Админ видит колонку
      else:
        label_3.visible = False  # Обычный пользователь не видит
