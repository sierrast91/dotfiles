#include "../lib/tcp_server.h"
#include "../lib/tcp_client.h"
#include <pthread.h>
#include <unistd.h>

typedef struct {
  tcp_server_t *server;
  uint16_t port;
} server_args_t;

void *server_thread_func(void *arg) {
  server_args_t *args = (server_args_t *)arg;
  tcp_server_t *server = args->server;
  uint16_t port = args->port;

  printf("Server %d: Initializing on port %d\n", port, port);
  if (tcp_server_init(server, port) != TCP_SERVER_ERR_NONE) {
    printf("Server %d: Failed to initialize\n", port);
    return NULL;
  }

  printf("Server %d: Waiting for clients...\n", port);

  // Accept up to 5 clients with timeout
  for (int i = 0; i < 5; i++) {
    int client_id = tcp_server_accept(server);
    if (client_id >= 0) {
      printf("Server %d: Client %d connected\n", port, client_id);

      // Send welcome message
      tcp_server_send(server, client_id, "Server: Welcome to port %d\n", port);

      // Receive data
      char buf[256];
      int bytes_recv = tcp_server_recv(server, client_id, buf, sizeof(buf) - 1);
      if (bytes_recv > 0) {
        buf[bytes_recv] = '\0';
        printf("Server %d: Received from client %d: %s\n", port, client_id, buf);

        // Echo back
        tcp_server_send(server, client_id, "Server: Echo - %s", buf);
      }

      tcp_server_close(server, client_id);
      printf("Server %d: Client %d disconnected\n", port, client_id);
    }

    sleep(1);
  }

  tcp_server_stop(server);
  printf("Server %d: Stopped\n", port);
  return NULL;
}

void *client_thread_func(void *arg) {
  sleep(2); // Give servers time to start

  printf("Client: Attempting to connect to server on port 8080\n");
  int client_id_1;
  if (tcp_connect(&client_id_1, "127.0.0.1", 8080) == TCP_CLIENT_ERR_NONE) {
    printf("Client: Connected to port 8080\n");
    tcp_send(client_id_1, "Client message to server 1");

    sleep(1);
    close(client_id_1);
    printf("Client: Disconnected from port 8080\n");
  } else {
    printf("Client: Failed to connect to port 8080\n");
  }

  sleep(1);

  printf("Client: Attempting to connect to server on port 8081\n");
  int client_id_2;
  if (tcp_connect(&client_id_2, "127.0.0.1", 8081) == TCP_CLIENT_ERR_NONE) {
    printf("Client: Connected to port 8081\n");
    tcp_send(client_id_2, "Client message to server 2");

    sleep(1);
    close(client_id_2);
    printf("Client: Disconnected from port 8081\n");
  } else {
    printf("Client: Failed to connect to port 8081\n");
  }

  return NULL;
}

int main() {
  printf("=== TCP Server & Client Multi-Server Test ===\n\n");

  tcp_server_t server1, server2;
  pthread_t server_thread1, server_thread2, client_thread;

  server_args_t server1_args = {&server1, 8080};
  server_args_t server2_args = {&server2, 8081};

  // Create server threads
  pthread_create(&server_thread1, NULL, server_thread_func, &server1_args);
  pthread_create(&server_thread2, NULL, server_thread_func, &server2_args);

  // Create client thread
  pthread_create(&client_thread, NULL, client_thread_func, NULL);

  // Wait for threads to complete
  pthread_join(server_thread1, NULL);
  pthread_join(server_thread2, NULL);
  pthread_join(client_thread, NULL);

  printf("\n=== Test Complete ===\n");
  return 0;
}
