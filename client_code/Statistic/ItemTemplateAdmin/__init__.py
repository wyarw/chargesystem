from ._anvil_designer import ItemTemplateAdminTemplate
from anvil import *

class ItemTemplateAdmin(ItemTemplateAdminTemplate):
  def __init__(self, **properties):
    # self.item автоматически получает строку данных (словарь) из RepeatingPanel
    self.init_components(**properties)

    # Заполняем три колонки. 
    # Замени label_1, label_2, label_3 на РЕАЛЬНЫЕ имена твоих компонентов inside строки,
    # если ты переименовывал их в дизайнере.
    self.label_1.text = self.item.get('data', 'Нет даты')
    self.label_2.text = f"{self.item.get('kwt', '0')} кВт"
    self.label_3.text = f"Водитель: {self.item.get('user', 'Не указан')}"
