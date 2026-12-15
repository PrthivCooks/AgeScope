PYTHON ?= python3
CC ?= cc
WARN = -std=c11 -Wall -Wextra -Werror -O2
QCC ?= qcc
QNX_VARIANT ?= gcc_ntox86_64
.PHONY: all test demo qnx qnx-probe benchmark figure
.PHONY: test-ui verify

all: build/age-workload

build/age-workload: src/workload.c src/linux_transport.c src/transport.h
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(WARN) -D_POSIX_C_SOURCE=200809L -Isrc -pthread src/workload.c src/linux_transport.c $(LDFLAGS) -o $@

qnx-probe:
	mkdir -p build
	$(QCC) -V$(QNX_VARIANT) -o build/qnx-probe qnx/probe.c

qnx: qnx-probe
	$(QCC) -V$(QNX_VARIANT) $(WARN) -D_QNX_SOURCE -Isrc src/workload.c qnx/native.c -o build/qnx-age-workload

test: all
	$(PYTHON) -m unittest discover -s tests -v

test-ui:
	$(PYTHON) -m host results/seed-11.loss.trace --budget-us 5000 --html build/loss-test.html
	node tests/report_controls.cjs

verify: test test-ui
	$(PYTHON) -m benchmarks.verify_archive

demo: all
	build/age-workload 36 11 7000 build/demo-oracle.csv > build/demo.trace
	$(PYTHON) -m host build/demo.trace --budget-us 5000 --json build/demo.json --html build/demo.html

benchmark: all
	$(PYTHON) -m benchmarks.run --output build/benchmark

figure: benchmark
	$(PYTHON) -m benchmarks.figure build/benchmark
