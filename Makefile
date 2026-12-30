VERSION := $(shell node -p "require('./package.json').version")

.PHONY: build test lint secrets site-check dist

build:
	npm ci --ignore-scripts && npm run build

test:
	npm test && python3 -B -m unittest discover -v

lint:
	node --check build.mjs src/*.js tests/*.js site/theme-init.js site/app.js && ruff check . && mypy server.py operations.py profiles.py demo.py scripts/build-site.py && bandit -ll -r server.py operations.py profiles.py demo.py scripts

secrets:
	docker run --rm --network none -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e 'GIT_CONFIG_VALUE_0=*' -v "$(CURDIR):/repo:ro" ghcr.io/betterleaks/betterleaks@sha256:f345c1ac502abc51ec334c3d815ad18a79fb1509555fc4496b2cb88e760681b3 git /repo -c /repo/.betterleaks.toml --no-banner --redact=100 --exit-code 1

site-check:
	python3 scripts/build-site.py --check

dist: build
	rm -rf dist
	mkdir -p "dist/station-panel-$(VERSION)"
	cp -R server.py operations.py profiles.py demo.py index.html login.html \
		app.js login.js styles.css assets \
		station-ops.socket station-ops@.service \
		station-profiles.socket station-profiles@.service \
		config.example.json README.md README.ru.md LICENSE CHANGELOG.md \
		"dist/station-panel-$(VERSION)/"
	COPYFILE_DISABLE=1 tar -C dist -czf "dist/station-panel-$(VERSION).tar.gz" "station-panel-$(VERSION)"
	rm -rf "dist/station-panel-$(VERSION)"
