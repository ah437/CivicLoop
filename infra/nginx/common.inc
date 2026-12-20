# Shared by the plain and the encrypted site.
client_max_body_size 64k;
client_body_timeout 10s;
server_tokens off;

location / {
    limit_req zone=each_visitor burst=40 nodelay;
    limit_req_status 429;
    proxy_pass http://api:8000;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    # Replace, never append: a visitor must not be able to choose their own address.
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_connect_timeout 3s;
    proxy_read_timeout 30s;
}
