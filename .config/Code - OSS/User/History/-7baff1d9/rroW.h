#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>

#define MAX_CLIENT 20

typedef enum {
  TCP_ERR_NONE,
  TCP_ERR_SOCKET,
  TCP_ERR_BIND,
  TCP_ERR_LISTEN,
  TCP_ERR_ACCEPT,
  TCP_ERR_NO_CLIENT_SLOT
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
