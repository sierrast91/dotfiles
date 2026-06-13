#ifndef TCP_SERVER_H
#define TCP_SERVER_H

#include "tcp_common.h"

typedef enum {
  TCP_SERVER_ERR_NONE,
  TCP_SERVER_ERR_SOCKET,
  TCP_SERVER_ERR_BIND,
  TCP_SERVER_ERR_LISTEN,
  TCP_SERVER_ERR_ACCEPT,
  TCP_SERVER_ERR_NO_CLIENT_SLOT
} tcp_server_err_t;

typedef struct {
  int server_fd;
  struct {
    int client_fd;
    int is_active;
  } clients[MAX_CLIENT];
} tcp_server_t;

tcp_server_err_t tcp_server_init(tcp_server_t *server, uint16_t port);
int tcp_server_accept(tcp_server_t *server);
void tcp_server_send(tcp_server_t *server, int client_id, const char *fmt, ...);
int tcp_server_recv(tcp_server_t *server, int client_id, char *buf, int len);
void tcp_server_close(tcp_server_t *server, int client_id);
void tcp_server_stop(tcp_server_t *server);

#endif
