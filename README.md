# Mero

Каталог событий с регистрацией и отправкой билетов по почте.

Для разработки выполните `make docker-up`, затем откройте <http://localhost:8000>.
В другом терминале выполните `make docker-shell` и внутри контейнера `python manage.py createsuperuser`.
Администрирование доступно по адресу <http://localhost:8000/admin/>.
Команда `make docker-down` сохраняет данные.

Для локальной разработки с Python 3.15 и uv скопируйте `deploy/.env.example` в новый файл `.env`,
выполните `make install-dev`, `make migrate`, `make check` и `make run`.
