COMPOSE := docker compose
CORE := qdrant embed-model-init conv-model
APP := api dashboard

.DEFAULT_GOAL := help
.PHONY: help up p1 p2 p3 down stop restart build logs ps pull-model clean fclean re

help: ## Show this help
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

up: ## Start core services only (qdrant, embed-model-init, conv-model)
	$(COMPOSE) up -d $(CORE)

p1: ## Part 1: standalone watcher + dashboard (removes the API watcher)
	IOC_PART=1 $(COMPOSE) rm -sf $(APP)
	$(MAKE) up
	IOC_PART=1 $(COMPOSE) up -d --build indexer dashboard

p2: ## Part 2: API hosts watcher + dashboard (removes the standalone watcher)
	API_APP=p2.src.main:app IOC_PART=2 $(COMPOSE) rm -sf indexer
	$(MAKE) up
	API_APP=p2.src.main:app IOC_PART=2 $(COMPOSE) up -d --build $(APP)

p3: ## Part 3: patch API hosts watcher + dashboard (removes the standalone watcher)
	API_APP=p3.src.main:app IOC_PART=3 $(COMPOSE) rm -sf indexer
	$(MAKE) up
	API_APP=p3.src.main:app IOC_PART=3 $(COMPOSE) up -d --build $(APP)

build: ## Build all images
	$(COMPOSE) build

down: ## Stop and remove containers (keeps volumes)
	$(COMPOSE) down

stop: ## Stop containers without removing them
	$(COMPOSE) stop

restart: down up ## Restart core services

logs: ## Follow logs (usage: make logs s=qdrant)
	$(COMPOSE) logs -f $(s)

ps: ## List containers
	$(COMPOSE) ps

clean: down ## Remove containers and volumes (wipes qdrant + ollama data)
	$(COMPOSE) down -v

fclean: clean ## Also remove built images
	$(COMPOSE) down -v --rmi local

re: fclean p1 ## Full rebuild, then start p1
