#ifndef AGESCOPE_TRANSPORT_H
#define AGESCOPE_TRANSPORT_H
#include <stdint.h>

struct request {
    uint32_t sequence;
    uint32_t sample;
    uint32_t service_us;
};
void transport_open(void);
void transport_close(void);
void send_request(struct request *request);
int receive_request(struct request *request);
void reply_request(int token, uint32_t sequence);
void mark(const char *stage, uint32_t number, uint32_t sample);
void fatal(const char *operation);
uint64_t monotonic_ns(void);
#endif
