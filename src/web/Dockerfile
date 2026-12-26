FROM node:22-bookworm-slim
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG API_INTERNAL_ORIGIN=http://api:8000
ENV API_INTERNAL_ORIGIN=${API_INTERNAL_ORIGIN}
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build
USER node
CMD ["npm", "start"]
