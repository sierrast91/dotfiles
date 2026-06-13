#include "tcp_client.h"

#include <stdarg.h>
#include <stdbool.h>

struct {
  bool is_active;
  int client_fd;
} client_arr[MAX_CLIENT];

int tcp_client_count(void) {
  int count = 0;
  for (int i = 0; i < MAX_CLIENT; i++) {
    if (client_arr[i].is_active) {
      count++;
    }
  }
  return count;
}
int tcp_client_slot(void) {
  int slot = -1;
  for (int i = 0; i < MAX_CLIENT; i++) {
    if (!client_arr[i].is_active) {
      slot = i;
      return slot;
    }
  }
  return slot;
}

tcp_client_err_t tcp_connect(int *client_id, const char *addr, uint16_t port) {
  int slot = tcp_client_slot();
  if (slot == -1)
    return TCP_CLIENT_ERR_SLOT;
  int client_fd;
  struct sockaddr_in serv_addr;

  if ((client_fd = socket(AF_INET, SOCK_STREAM, 0)) < 0) {
    return TCP_CLIENT_ERR_SOCKET;
  }
  serv_addr.sin_family = AF_INET;
  serv_addr.sin_port = htons(port);
  if (inet_pton(AF_INET, addr, &serv_addr.sin_addr) <= 0) {
    return TCP_CLIENT_ERR_ADDR;
  }

  int status;
  if ((status = connect(client_fd, (struct sockaddr *)&serv_addr,
                        sizeof(serv_addr))) < 0) {
    return TCP_CLIENT_ERR_CONNECT;
  }
  client_arr[slot].is_active = true;
  client_arr[slot].client_fd = client_fd;
  return TCP_CLIENT_ERR_NONE;
}

void tcp_send(int client_id, const char *fmt, ...) {
  char buf[1024];
  va_list args;
  va_start(args, fmt);
  int len = vsnprintf(buf, sizeof(buf), fmt, args);
  va_end(args);
  if (len > sizeof(buf)) {
    len = sizeof(buf) - 1;
  }
  int total_send = 0;
  while (total_send < len) {
    int bytes_send = send(client_arr[client_id].client_fd, &buf[total_send],
                          len - total_send, 0);
    if (bytes_send < 0) {
      printf("send error happend\n");
      break;
    }
    total_send += bytes_send;
  }
}

void tcp_close(int client_id) {
  close(client_arr[client_id].client_fd);
  client_arr[client_id].is_active = false;
}
