CREATE DATABASE IF NOT EXISTS sih26089_coop;
USE sih26089_coop;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(120) NOT NULL UNIQUE,
  phone VARCHAR(20) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('customer','worker','admin') NOT NULL DEFAULT 'customer',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS services (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(80) NOT NULL UNIQUE,
  description VARCHAR(255),
  base_price DECIMAL(10,2) NOT NULL DEFAULT 300
);

CREATE TABLE IF NOT EXISTS workers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  primary_skill VARCHAR(80) NOT NULL,
  experience INT DEFAULT 0,
  city VARCHAR(100) NOT NULL,
  pincode VARCHAR(10) NOT NULL,
  bio TEXT,
  verified TINYINT(1) DEFAULT 0,
  available TINYINT(1) DEFAULT 1,
  rating DECIMAL(3,2) DEFAULT 5.00,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  customer_id INT NOT NULL,
  worker_id INT NULL,
  service_id INT NOT NULL,
  booking_date DATETIME NOT NULL,
  address VARCHAR(255) NOT NULL,
  city VARCHAR(100) NOT NULL,
  pincode VARCHAR(10) NOT NULL,
  urgency ENUM('standard','urgent','emergency') DEFAULT 'standard',
  notes TEXT,
  status VARCHAR(30) DEFAULT 'Searching',
  payment_status VARCHAR(30) DEFAULT 'Pending (demo)',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (customer_id) REFERENCES users(id),
  FOREIGN KEY (worker_id) REFERENCES workers(id),
  FOREIGN KEY (service_id) REFERENCES services(id)
);

CREATE TABLE IF NOT EXISTS reviews (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  customer_id INT NOT NULL,
  worker_id INT NOT NULL,
  rating TINYINT NOT NULL,
  review TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY one_review_per_booking (booking_id),
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (customer_id) REFERENCES users(id),
  FOREIGN KEY (worker_id) REFERENCES workers(id)
);

INSERT IGNORE INTO services(name,description,base_price) VALUES
('Electrician','Electrical repair and installation support',350),
('Plumber','Pipe, tap and water connection services',300),
('Carpenter','Furniture repair and woodwork',400),
('Painter','Home and community painting services',500),
('Cleaner','House and office cleaning',250),
('Gardener','Garden maintenance and landscaping',300),
('Caregiver','Non-medical household care support',450),
('Technician','Appliance and general technical support',400),
('Driver','Local driving services',350),
('Domestic Helper','Household assistance',250);

-- After registering a normal account, promote it to admin using:
-- UPDATE users SET role='admin' WHERE email='your-email@example.com';
