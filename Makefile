HOST_XU_ROOT ?= $(if $(wildcard ../../ripetap/xu/bin/xu),$(abspath ../../ripetap/xu),$(abspath ../xu))
ifeq ($(origin XU), undefined)
ifneq ($(wildcard $(HOST_XU_ROOT)/bin/xu),)
export XU := $(HOST_XU_ROOT)/bin/xu
export XU_STDLIB_ROOT := $(HOST_XU_ROOT)/src
export XUPATH := $(HOST_XU_ROOT)/src
else
XU := xu
endif
endif
PYTHON ?= python3

.PHONY: manifest verify pack build check smoke test package-host install-app screenshot screenshot-store screenshot-sponsor install clean

manifest:
	$(PYTHON) scripts/gen_manifest.py

verify:
	$(PYTHON) scripts/verify.py

pack: manifest verify
	$(PYTHON) scripts/pack.py

build: | build_dir
	$(XU) build . -o build/assets

build_dir:
	mkdir -p build

check:
	$(PYTHON) scripts/check_layering.py
	$(XU) check .
	$(XU) check --target=xuos-x64 .
	$(XU) check --target=xuos-arm64 .

smoke: build
	./build/assets --smoke

test:
	$(XU) run tests/store_install_test.xu

package-host: manifest verify build
	$(PYTHON) scripts/package.py --target macos-arm64 --bin build/assets --out-dir dist/local-store --archive --macos-app

install-app: manifest verify build
	$(PYTHON) scripts/package.py --target macos-arm64 --bin build/assets --out-dir dist/local-store --macos-app --install-app /Applications/Assets.app

screenshot: build
	./build/assets --headless --screenshot build/screenshot.png

screenshot-store: build
	./build/assets --headless --mode store --screenshot build/screenshot_store.png

screenshot-sponsor: build
	./build/assets --headless --mode sponsor --screenshot build/screenshot_sponsor.png

install: manifest verify build
	$(PYTHON) scripts/install.py

clean:
	rm -rf build dist
