/* Linux measurement bench. Its wire log has a distinct identity. */
#include "transport.h"
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <unistd.h>

static int requests[2], replies[2];

static void transfer(int port, void *data, size_t size, int writing) {
    char *cursor = data;
    while (size > 0) {
        ssize_t count = writing ? write(port, cursor, size) : read(port, cursor, size);
        if (count < 0 && errno == EINTR) continue;
        if (count < 0) fatal(writing ? "write pipe" : "read pipe");
        if (count == 0) {
            errno = EPIPE;
            fatal("unexpected end of pipe");
        }
        cursor += count;
        size -= (size_t)count;
    }
}

void transport_open(void) {
    if (pipe(requests) == -1 || pipe(replies) == -1) fatal("pipe");
    if (puts("# AGESCOPE LINUX MEASURED v1") < 0) fatal("stdout");
}

void send_request(struct request *request) {
    uint32_t reply;
    transfer(requests[1], request, sizeof *request, 1);
    transfer(replies[0], &reply, sizeof reply, 0);
    if (reply != request->sequence) {
        errno = EPROTO;
        fatal("unexpected reply ID");
    }
}

int receive_request(struct request *request) {
    transfer(requests[0], request, sizeof *request, 0);
    return replies[1];
}

void reply_request(int token, uint32_t sequence) {
    transfer(token, &sequence, sizeof sequence, 1);
}

void mark(const char *stage, uint32_t number, uint32_t sample) {
    uint64_t now = monotonic_ns();
    int written;
    if (sample)
        written = printf("ns:%" PRIu64 " AGE1 %s 1 %u %u\n", now, stage, number, sample);
    else
        written = printf("ns:%" PRIu64 " AGE1 %s 1 %u\n", now, stage, number);
    if (written < 0) fatal("write marker");
}

void transport_close(void) {
    for (int i = 0; i < 2; ++i)
        if (close(requests[i]) == -1 || close(replies[i]) == -1) fatal("close");
}
