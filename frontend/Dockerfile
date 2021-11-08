FROM nginx:1.21.3-alpine

RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/

COPY ./asgard_external_chat/build /var/www/asgard/frontend/asgard_external_chat
COPY ./asgard_frontend/build /var/www/asgard/frontend/asgard_frontend