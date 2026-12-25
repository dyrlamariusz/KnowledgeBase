FROM node:20-alpine

WORKDIR /app

# Copy dependency manifests
COPY package.json package-lock.json* ./

# Install dependencies
RUN npm install

# Copy the application code
COPY . .

# Ekspozycja portu
EXPOSE 3000

# Start the application
CMD ["npm", "start"]