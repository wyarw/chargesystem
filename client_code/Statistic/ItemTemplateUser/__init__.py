from ._anvil_designer import ItemTemplateUserTemplate
from anvil import *
import anvil.server

class ItemTemplateUser(ItemTemplateUserTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    self.label_1.text = self.item.get('data', 'Нет даты')
    kwh_val = float(self.item.get('kwt', 0))
    self.label_2.text = f"{kwh_val:.3f} кВт·ч"
