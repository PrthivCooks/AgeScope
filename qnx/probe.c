/* Run with tracelogger active. AgeScope reserves event 731 for its protocol. */
#include <stdio.h>
#include <sys/trace.h>
int main(void) {
    if (TraceEvent(_NTO_TRACE_INSERTUSRSTREVENT, 731, "AGE1 sample 1 1") == -1) {
        perror("TraceEvent");
        return 1;
    }
    return 0;
}
