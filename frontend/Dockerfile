# Frontend Dockerfile for Railway
FROM node:20-alpine

WORKDIR /app

# Copy package files and install
COPY package*.json ./
RUN npm ci

# Copy prisma schema and generate client
COPY prisma ./prisma
RUN npx prisma generate

# Copy all files
COPY . .

# Build
RUN npm run build

# Railway sets PORT
EXPOSE 3000

# Start with npm start (uses next start internally)
CMD ["npm", "start"]
