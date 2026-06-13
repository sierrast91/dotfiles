#ifndef TCP_CLIENT_H
#define TCP_CLIENT_H

#include "tcp_common.h"

#define FD_ERR 0x14531453

typedef enum {
  TCP_CLIENT_ERR_NONE,
  TCP_CLIENT_ERR_SLOT,
  TCP_CLIENT_ERR_SOCKET,
  TCP_CLIENT_ERR_CONNECT,
  TCP_CLIENT_ERR_ADDR
} tcp_client_err_t;

typedef struct {
  const char *addr;
  uint16_t port;
  int fd;
} tcp_client_t;

tcp_client_err_t tcp_connect(int *client_id, const char *addr, uint16_t port);
void tcp_send(int fd, const char *fmt, ...);

#endif
