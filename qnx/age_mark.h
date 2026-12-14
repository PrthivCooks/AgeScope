/* Include in a QNX SDP 8.0 application. Return value follows TraceEvent(). */
#ifndef AGESCOPE_AGE_MARK_H
#define AGESCOPE_AGE_MARK_H
#include <stdint.h>
#include <process.h>
#include <stdio.h>
#include <sys/trace.h>
#include <unistd.h>

#define AGESCOPE_EVENT_ID 731

static inline int age_mark(const char *stage, uint32_t stream, uint32_t id, uint32_t sample) {
    char payload[96];
    if (sample)
        snprintf(payload, sizeof payload, "AGE1 %s %u %u %u", stage, stream, id, sample);
    else
        snprintf(payload, sizeof payload, "AGE1 %s %u %u", stage, stream, id);
    return TraceEvent(_NTO_TRACE_INSERTUSRSTREVENT, AGESCOPE_EVENT_ID, payload);
}

static inline int age_bind_client(uint32_t stream) {
    return age_mark("client", stream, (uint32_t)getpid(), (uint32_t)gettid());
}
#endif
