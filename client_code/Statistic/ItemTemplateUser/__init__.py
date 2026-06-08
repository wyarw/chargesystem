from ._anvil_designer import ItemTemplateUserTemplate
from anvil import *

class ItemTemplateUser(ItemTemplateUserTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    # Заполняем строго две колонки.
    # Проверь, как называются эти два Label компонента внутри шаблона ItemTemplateUser.
    self.label_1.text = self.item.get('data', 'Нет даты')
    self.label_2.text = f"{self.item.get('kwt', '0')} кВт"
