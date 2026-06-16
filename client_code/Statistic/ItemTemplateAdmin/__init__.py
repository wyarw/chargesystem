from ._anvil_designer import ItemTemplateAdminTemplate
from anvil import *
import anvil.server

class ItemTemplateAdmin(ItemTemplateAdminTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    self.label_1.text = self.item.get('data', 'Нет даты')
    kwh_val = float(self.item.get('kwt', 0))
    self.label_2.text = f"{kwh_val:.3f} кВт·ч"
    self.label_3.text = f"{self.item.get('user', 'Не указан')}"
