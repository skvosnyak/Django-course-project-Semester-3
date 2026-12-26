COMPOSE := docker compose
TOOLS := $(COMPOSE) --profile tools
MANAGE := $(COMPOSE) exec shelter-app python manage.py
PYTHON := .venv/bin/python
LOCAL_ADDR ?= 127.0.0.1:8080

.PHONY: env-up env-down env-cleanup socat-up socat-down \
        shelter-app-run shelter-app-stop shelter-app-logs \
        project-up project-down project-up-rebuild ps \
        makemigrations migrate superuser shell test check local-init local-run seed staff-password

env-up:
	@$(COMPOSE) up -d --wait postgres

env-down:
	@$(COMPOSE) stop postgres

env-cleanup:
	@printf "Удалить все данные PostgreSQL из out/.pgdata? [y/N] "; \
	if read -r ans && [ "$$ans" = "y" ]; then \
		$(TOOLS) down && \
		docker run --rm -v "$(CURDIR)/out:/out" alpine rm -rf /out/.pgdata && \
		echo "Данные PostgreSQL удалены"; \
	else \
		echo "Удаление отменено"; \
	fi

socat-up:
	@$(TOOLS) up -d --wait socat

socat-down:
	@$(TOOLS) stop socat

shelter-app-run:
	@$(COMPOSE) up -d --wait shelter-app

shelter-app-stop:
	@$(COMPOSE) stop shelter-app

shelter-app-logs:
	@$(COMPOSE) logs -f shelter-app

project-up: shelter-app-run
	@$(MANAGE) migrate

project-down:
	@$(TOOLS) down

project-up-rebuild:
	@$(COMPOSE) build shelter-app
	@$(MAKE) project-up

ps:
	@$(TOOLS) ps -a

makemigrations:
	@$(COMPOSE) exec --user "$$(id -u):$$(id -g)" shelter-app python manage.py makemigrations

migrate check test shell:
	@$(MANAGE) $@

superuser:
	@$(MANAGE) createsuperuser

local-init:
	@python3 -m venv .venv
	@$(PYTHON) -m pip install -r requirements.txt

local-run: socat-up
	@set -a && . ./.env && set +a && \
		$(PYTHON) manage.py migrate && \
		exec $(PYTHON) manage.py runserver $(LOCAL_ADDR)

seed:
	@$(MANAGE) seed_demo

staff-password:
	@$(MANAGE) changepassword demo_staff
