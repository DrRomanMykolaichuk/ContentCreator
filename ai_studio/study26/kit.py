from zipfile import ZIP_DEFLATED, ZipFile

from ..reliability.kit import materials, page
from .cases import samples

INSTRUCTIONS = """AI Studio 2.6 · 30 тем, 120 версій

Координатор зберігає Coordinator.html у себе. Кожній людині окремо передайте
лише Reader-A.html або Reader-B.html. Файли працюють без мережі у браузері.
Експерти не обговорюють відповіді до завершення оцінювання.

Спочатку дайте власні відповіді на 60 завдань. Після фіксації рішень
повернення до них неможливе. Далі перевірте кожну версію окремо.
Звірте подані ключі з правилом. Перевірте проміжну дію, потім висновок
пояснення. Якщо є кілька різних помилок, вкажіть їх у коментарі.
Працюйте з перервами. Зберігайте й відновлюйте чернетку свого бланка.
Поверніть координатору тільки підсумковий JSON. Не вказуйте особистих даних.

Координатор імпортує два результати та звіряє спірні оцінки з умовами.
Кодована рецензія не дає дозволу на експорт SCORM.
"""


def write_kit(result, archive):
    readers, coordinator = materials(result, list(samples()), paired26=True)
    coordinator["study26"] = result["study26"]
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        for reader in readers:
            z.writestr(f"Reader-{reader['reader']}.html", page("reader.js", reader))
        z.writestr("Coordinator.html", page("coordinator.js", coordinator))
        z.writestr("START-UK.txt", INSTRUCTIONS)
