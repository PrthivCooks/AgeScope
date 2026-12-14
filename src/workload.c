/* A seeded two-thread sensor/service workload with an independent timing log. */
#include "transport.h"
#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

void fatal(const char *operation) {
    perror(operation);
    exit(EXIT_FAILURE);
}

uint64_t monotonic_ns(void) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) == -1) fatal("clock_gettime");
    return (uint64_t)now.tv_sec * 1000000000u + (uint64_t)now.tv_nsec;
}

static void delay_us(uint32_t duration) {
    struct timespec remaining = {duration / 1000000u, (long)(duration % 1000000u) * 1000L};
    while (nanosleep(&remaining, &remaining) == -1)
        if (errno != EINTR) fatal("nanosleep");
}

static void check_thread(int error, const char *operation) {
    if (error) {
        errno = error;
        fatal(operation);
    }
}

static void *worker(void *arg) {
    uint32_t count = *(const uint32_t *)arg;
    for (uint32_t i = 0; i < count; ++i) {
        struct request request;
        int token = receive_request(&request);
        mark("receive", request.sequence, request.sample);
        delay_us(request.service_us);
        mark("reply", request.sequence, request.sample);
        reply_request(token, request.sequence);
    }
    return NULL;
}

static uint32_t argument(const char *input, uint32_t upper) {
    char *end;
    errno = 0;
    unsigned long value = strtoul(input, &end, 10);
    if (errno || *end || end == input || value < 1 || value > upper) {
        fprintf(stderr, "Expected an integer in 1..%u; received %s\n", upper, input);
        exit(2);
    }
    return (uint32_t)value;
}

static uint32_t draw(uint32_t *state) {
    *state = *state * 1664525u + 1013904223u;
    return *state >> 8;
}

int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "Usage: age-workload COUNT SEED FAULT_US ORACLE.csv\n");
        return 2;
    }
    uint32_t count = argument(argv[1], 10000);
    uint32_t seed = argument(argv[2], UINT32_MAX);
    uint32_t fault_us = argument(argv[3], 1000000u);
    FILE *oracle = fopen(argv[4], "w");
    if (!oracle) fatal("open oracle");
    if (fputs("request,sample,scenario,sampled_ns,send_ns,used_ns\n", oracle) < 0) fatal("oracle header");
    transport_open();
    pthread_t thread;
    check_thread(pthread_create(&thread, NULL, worker, &count), "pthread_create");
    mark("plan", count, 0);
    uint32_t sample = 0;
    uint64_t sampled = 0;
    const char *labels[] = {"nominal", "input backlog", "slow service", "split delay", "sample reuse"};
    for (uint32_t seq = 1; seq <= count; ++seq) {
        unsigned scenario = draw(&seed) % 5;
        if (seq == 1 && scenario == 4) scenario = 0;
        if (scenario != 4) {
            sample = seq;
            sampled = monotonic_ns();
            mark("sample", sample, 0);
            mark("published", sample, 0);
        }
        uint32_t hold = 150 + draw(&seed) % 150;
        uint32_t service = 180 + draw(&seed) % 160;
        if (scenario == 1 || scenario == 4) hold += fault_us;
        if (scenario == 2) service += fault_us;
        if (scenario == 3) {
            hold += fault_us / 2;
            service += fault_us / 2;
        }
        delay_us(hold);
        struct request request = {seq, sample, service};
        uint64_t sent = monotonic_ns();
        mark("send", seq, sample);
        send_request(&request);
        mark("returned", seq, sample);
        mark("use", seq, sample);
        uint64_t used = monotonic_ns();
        if (fprintf(oracle, "%u,%u,%s,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",
                    seq, sample, labels[scenario], sampled, sent, used) < 0) fatal("write oracle");
    }
    mark("end", count, 0);
    check_thread(pthread_join(thread, NULL), "pthread_join");
    transport_close();
    if (fflush(stdout) || fclose(oracle)) fatal("flush output");
    return 0;
}
