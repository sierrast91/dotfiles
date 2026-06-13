#include "tcp_server.h"

tcp_server_err_t tcp_server_init(tcp_server_t *server, uint16_t port) {
  if (!server) {
    return TCP_SERVER_ERR_SOCKET;
  }

  struct sockaddr_in serv_addr;

  if ((server->server_fd = socket(AF_INET, SOCK_STREAM, 0)) < 0) {
    return TCP_SERVER_ERR_SOCKET;
  }

  int opt = 1;
  if (setsockopt(server->server_fd, SOL_SOCKET, SO_REUSEADDR, &opt,
                 sizeof(opt)) < 0) {
    return TCP_SERVER_ERR_SOCKET;
  }

  serv_addr.sin_family = AF_INET;
  serv_addr.sin_addr.s_addr = htonl(INADDR_ANY);
  serv_addr.sin_port = htons(port);

  if (bind(server->server_fd, (struct sockaddr *)&serv_addr,
           sizeof(serv_addr)) < 0) {
    return TCP_SERVER_ERR_BIND;
  }

  if (listen(server->server_fd, 5) < 0) {
    return TCP_SERVER_ERR_LISTEN;
  }

  for (int i = 0; i < MAX_CLIENT; i++) {
    server->clients[i].is_active = 0;
    server->clients[i].client_fd = -1;
  }

  return TCP_SERVER_ERR_NONE;
}

int tcp_server_accept(tcp_server_t *server) {
  if (!server) {
    return -1;
  }

  struct sockaddr_in client_addr;
  socklen_t client_len = sizeof(client_addr);

  int client_fd =
      accept(server->server_fd, (struct sockaddr *)&client_addr, &client_len);
  if (client_fd < 0) {
    return -1;
  }

  // Find available slot
  for (int i = 0; i < MAX_CLIENT; i++) {
    if (!server->clients[i].is_active) {
      server->clients[i].is_active = 1;
      server->clients[i].client_fd = client_fd;
      return i;
    }
  }

  // No slot available, close connection
  close(client_fd);
  return -1;
}

void tcp_server_send(tcp_server_t *server, int client_id, const char *fmt, ...) {
  if (!server || client_id < 0 || client_id >= MAX_CLIENT ||
      !server->clients[client_id].is_active) {
    return;
  }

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
    int bytes_send = send(server->clients[client_id].client_fd, &buf[total_send],
                          len - total_send, 0);
    if (bytes_send < 0) {
      printf("send error happened\n");
      break;
    }
    total_send += bytes_send;
  }
}

int tcp_server_recv(tcp_server_t *server, int client_id, char *buf, int len) {
  if (!server || client_id < 0 || client_id >= MAX_CLIENT ||
      !server->clients[client_id].is_active) {
    return -1;
  }

  int bytes_recv = recv(server->clients[client_id].client_fd, buf, len, 0);
  return bytes_recv;
}

void tcp_server_close(tcp_server_t *server, int client_id) {
  if (!server || client_id < 0 || client_id >= MAX_CLIENT) {
    return;
  }

  if (server->clients[client_id].is_active) {
    close(server->clients[client_id].client_fd);
    server->clients[client_id].is_active = 0;
    server->clients[client_id].client_fd = -1;
  }
}

void tcp_server_stop(tcp_server_t *server) {
  if (!server) {
    return;
  }

  for (int i = 0; i < MAX_CLIENT; i++) {
    if (server->clients[i].is_active) {
      tcp_server_close(server, i);
    }
  }
  if (server->server_fd >= 0) {
    close(server->server_fd);
    server->server_fd = -1;
  }
}
