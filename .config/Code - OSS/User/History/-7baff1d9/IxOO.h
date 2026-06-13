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
  uint16_t port;
  int server_fd;
} tcp_server_t;

tcp_server_err_t tcp_server_init(uint16_t port);
int tcp_server_accept(void);
void tcp_server_send(int client_id, const char *fmt, ...);
int tcp_server_recv(int client_id, char *buf, int len);
void tcp_server_close(int client_id);
void tcp_server_stop(void);
