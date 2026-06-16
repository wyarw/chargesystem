from ._anvil_designer import ItemTemplateUserTemplate
from anvil import *
import anvil.server

class ItemTemplateUser(ItemTemplateUserTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    self.label_1.text = self.item.get('data', 'Нет даты')
    self.label_2.text = f"{self.item.get('kwt', '0')} кВт·ч"
