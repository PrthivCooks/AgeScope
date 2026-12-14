/* Native path for QNX SDP 8.0. Worker threads share a private channel. */
#include "transport.h"
#include "age_mark.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/neutrino.h>
#include <string.h>
#include <unistd.h>

static int channel, connection;

void transport_open(void) {
    channel = ChannelCreate(_NTO_CHF_PRIVATE);
    if (channel == -1) fatal("ChannelCreate");
    connection = ConnectAttach(0, getpid(), channel, _NTO_SIDE_CHANNEL, 0);
    if (connection == -1) fatal("ConnectAttach");
}

void send_request(struct request *request) {
    uint32_t answer = 0;
    if (MsgSend(connection, request, sizeof *request, &answer, sizeof answer) == -1)
        fatal("MsgSend");
    if (answer != request->sequence) {
        errno = EPROTO;
        fatal("unexpected reply ID");
    }
}

int receive_request(struct request *request) {
    union {
        struct request message;
        struct _pulse pulse;
    } buffer;
    for (;;) {
        int rcvid = MsgReceive(channel, &buffer, sizeof buffer, NULL);
        if (rcvid == -1) fatal("MsgReceive");
        if (rcvid > 0) {
            *request = buffer.message;
            return rcvid;
        }
    }
}

void reply_request(int token, uint32_t sequence) {
    if (MsgReply(token, 0, &sequence, sizeof sequence) == -1) fatal("MsgReply");
}

void mark(const char *stage, uint32_t number, uint32_t sample) {
    if (age_mark(stage, 1, number, sample) == -1) fatal("TraceEvent");
    if (strcmp(stage, "plan") == 0 && age_bind_client(1) == -1) fatal("bind client thread");
}

void transport_close(void) {
    if (ConnectDetach(connection) == -1) fatal("ConnectDetach");
    if (ChannelDestroy(channel) == -1) fatal("ChannelDestroy");
}
