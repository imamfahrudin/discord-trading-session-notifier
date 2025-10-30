# Use a slim Python 3.9 image as the base
FROM python:3.9-slim

# Set the working directory inside the container
WORKDIR /app
# Copy the application files into the container
COPY . /app

# Update package lists and install dependencies, including git and tzdata
# git is needed for version control and tzdata for timezone management
RUN apt-get update && apt-get install -y git tzdata --no-install-recommends && rm -rf /var/lib/apt/lists/*

# Install Python dependencies from the requirements.txt file
RUN pip install --no-cache-dir -r requirements.txt

# Set an environment variable to unbuffer Python output
# This ensures that the output is immediately printed to the console
ENV PYTHONUNBUFFERED=1

# Define the command to run when the container starts
CMD ["python", "main.py"]
