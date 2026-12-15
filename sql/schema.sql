SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TRIGGER IF EXISTS `trg_cap_collected_water`;
DROP PROCEDURE IF EXISTS `calculate_collection`;
DROP PROCEDURE IF EXISTS `mark_maintenance_done`;
DROP VIEW IF EXISTS `v_maintenance_due`;
DROP VIEW IF EXISTS `v_monthly_collection`;
DROP VIEW IF EXISTS `v_installation_summary`;

DROP TABLE IF EXISTS `maintenance`;
DROP TABLE IF EXISTS `water_collection`;
DROP TABLE IF EXISTS `rainfall_records`;
DROP TABLE IF EXISTS `installations`;
DROP TABLE IF EXISTS `tanks`;
DROP TABLE IF EXISTS `catchment_areas`;
DROP TABLE IF EXISTS `buildings`;

SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE IF NOT EXISTS `buildings` (
    `building_id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(255) NOT NULL,
    `address` VARCHAR(500) NOT NULL,
    `city` VARCHAR(100) NOT NULL,
    `building_type` ENUM('residential', 'commercial', 'industrial', 'institutional') NOT NULL,
    `owner_name` VARCHAR(255),
    `contact` VARCHAR(50),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_buildings_city` (`city`),
    INDEX `idx_buildings_type` (`building_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `catchment_areas` (
    `catchment_id` INT AUTO_INCREMENT PRIMARY KEY,
    `building_id` INT NOT NULL,
    `surface_type` ENUM('roof', 'terrace', 'paved') NOT NULL,
    `area_sqm` DECIMAL(10,2) NOT NULL CHECK (`area_sqm` > 0),
    `runoff_coefficient` DECIMAL(3,2) NOT NULL CHECK (`runoff_coefficient` >= 0 AND `runoff_coefficient` <= 1),
    `notes` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`building_id`) REFERENCES `buildings`(`building_id`) ON DELETE CASCADE,
    INDEX `idx_catchment_building` (`building_id`),
    INDEX `idx_catchment_surface` (`surface_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `tanks` (
    `tank_id` INT AUTO_INCREMENT PRIMARY KEY,
    `building_id` INT NOT NULL,
    `tank_type` ENUM('underground', 'overhead', 'surface', 'modular') NOT NULL,
    `capacity_litres` INT NOT NULL CHECK (`capacity_litres` > 0),
    `material` ENUM('concrete', 'plastic', 'steel', 'fiberglass', 'masonry') NOT NULL,
    `installed_date` DATE,
    `status` ENUM('active', 'inactive', 'maintenance', 'decommissioned') DEFAULT 'active',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`building_id`) REFERENCES `buildings`(`building_id`) ON DELETE CASCADE,
    INDEX `idx_tanks_building` (`building_id`),
    INDEX `idx_tanks_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `installations` (
    `installation_id` INT AUTO_INCREMENT PRIMARY KEY,
    `building_id` INT NOT NULL,
    `catchment_id` INT NOT NULL,
    `tank_id` INT NOT NULL,
    `install_date` DATE NOT NULL,
    `cost` DECIMAL(12,2) CHECK (`cost` >= 0),
    `filter_type` ENUM('mesh', 'sand', 'charcoal', 'first_flush', 'multi_stage', 'none') DEFAULT 'none',
    `status` ENUM('active', 'inactive', 'under_maintenance', 'decommissioned') DEFAULT 'active',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`building_id`) REFERENCES `buildings`(`building_id`) ON DELETE CASCADE,
    FOREIGN KEY (`catchment_id`) REFERENCES `catchment_areas`(`catchment_id`) ON DELETE CASCADE,
    FOREIGN KEY (`tank_id`) REFERENCES `tanks`(`tank_id`) ON DELETE CASCADE,
    INDEX `idx_installations_building` (`building_id`),
    INDEX `idx_installations_status` (`status`),
    UNIQUE KEY `uk_installation_unique` (`building_id`, `catchment_id`, `tank_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `rainfall_records` (
    `rainfall_id` INT AUTO_INCREMENT PRIMARY KEY,
    `city` VARCHAR(100) NOT NULL,
    `record_date` DATE NOT NULL,
    `rainfall_mm` DECIMAL(6,2) NOT NULL CHECK (`rainfall_mm` >= 0),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_rainfall_city_date` (`city`, `record_date`),
    UNIQUE KEY `uk_rainfall_city_date` (`city`, `record_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `water_collection` (
    `collection_id` INT AUTO_INCREMENT PRIMARY KEY,
    `installation_id` INT NOT NULL,
    `record_date` DATE NOT NULL,
    `rainfall_mm` DECIMAL(6,2) NOT NULL CHECK (`rainfall_mm` >= 0),
    `estimated_litres` DECIMAL(12,2) NOT NULL CHECK (`estimated_litres` >= 0),
    `overflow_litres` DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (`overflow_litres` >= 0),
    `actual_litres` DECIMAL(12,2) CHECK (`actual_litres` >= 0),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`installation_id`) REFERENCES `installations`(`installation_id`) ON DELETE CASCADE,
    INDEX `idx_collection_installation_date` (`installation_id`, `record_date`),
    UNIQUE KEY `uk_collection_installation_date` (`installation_id`, `record_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `maintenance` (
    `maintenance_id` INT AUTO_INCREMENT PRIMARY KEY,
    `installation_id` INT NOT NULL,
    `maintenance_date` DATE NOT NULL,
    `task_type` ENUM('cleaning', 'repair', 'filter change', 'inspection') NOT NULL,
    `cost` DECIMAL(10,2) CHECK (`cost` >= 0),
    `technician` VARCHAR(255),
    `notes` TEXT,
    `next_due_date` DATE,
    `attachment_path` VARCHAR(500),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`installation_id`) REFERENCES `installations`(`installation_id`) ON DELETE CASCADE,
    INDEX `idx_maintenance_installation_date` (`installation_id`, `maintenance_date`),
    INDEX `idx_maintenance_next_due` (`next_due_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP VIEW IF EXISTS `v_installation_summary`;
CREATE VIEW `v_installation_summary` AS
SELECT 
    i.`installation_id`,
    b.`name` AS building_name,
    b.`city`,
    ca.`area_sqm` AS catchment_area,
    ca.`surface_type`,
    ca.`runoff_coefficient`,
    t.`capacity_litres` AS tank_capacity,
    t.`tank_type`,
    t.`material` AS tank_material,
    i.`install_date`,
    i.`cost` AS installation_cost,
    i.`filter_type`,
    i.`status`,
    COALESCE(SUM(wc.`actual_litres`), 0) AS total_collected,
    COALESCE(SUM(wc.`overflow_litres`), 0) AS total_overflow,
    COUNT(wc.`collection_id`) AS collection_records,
    MAX(wc.`record_date`) AS last_collection_date
FROM `installations` i
JOIN `buildings` b ON i.`building_id` = b.`building_id`
JOIN `catchment_areas` ca ON i.`catchment_id` = ca.`catchment_id`
JOIN `tanks` t ON i.`tank_id` = t.`tank_id`
LEFT JOIN `water_collection` wc ON i.`installation_id` = wc.`installation_id`
GROUP BY i.`installation_id`;

DROP VIEW IF EXISTS `v_monthly_collection`;
CREATE VIEW `v_monthly_collection` AS
SELECT 
    i.`installation_id`,
    b.`name` AS building_name,
    b.`city`,
    DATE_FORMAT(wc.`record_date`, '%Y-%m') AS month,
    SUM(wc.`rainfall_mm`) AS total_rainfall_mm,
    SUM(wc.`estimated_litres`) AS total_estimated_litres,
    SUM(wc.`actual_litres`) AS total_actual_litres,
    SUM(wc.`overflow_litres`) AS total_overflow_litres,
    COUNT(*) AS record_count
FROM `water_collection` wc
JOIN `installations` i ON wc.`installation_id` = i.`installation_id`
JOIN `buildings` b ON i.`building_id` = b.`building_id`
GROUP BY i.`installation_id`, DATE_FORMAT(wc.`record_date`, '%Y-%m')
ORDER BY i.`installation_id`, month;

DROP VIEW IF EXISTS `v_maintenance_due`;
CREATE VIEW `v_maintenance_due` AS
SELECT 
    m.`maintenance_id`,
    i.`installation_id`,
    b.`name` AS building_name,
    b.`city`,
    m.`maintenance_date`,
    m.`task_type`,
    m.`cost`,
    m.`technician`,
    m.`next_due_date`,
    m.`attachment_path`,
    CASE 
        WHEN m.`next_due_date` < CURDATE() THEN 'overdue'
        WHEN m.`next_due_date` <= DATE_ADD(CURDATE(), INTERVAL 7 DAY) THEN 'upcoming'
        ELSE 'scheduled'
    END AS due_status,
    DATEDIFF(m.`next_due_date`, CURDATE()) AS days_until_due
FROM `maintenance` m
JOIN `installations` i ON m.`installation_id` = i.`installation_id`
JOIN `buildings` b ON i.`building_id` = b.`building_id`
WHERE m.`next_due_date` IS NOT NULL
ORDER BY m.`next_due_date`;

DELIMITER //

DROP PROCEDURE IF EXISTS `calculate_collection`//
CREATE PROCEDURE `calculate_collection`(
    IN p_installation_id INT,
    IN p_start_date DATE,
    IN p_end_date DATE
)
BEGIN
    DECLARE v_catchment_area DECIMAL(10,2);
    DECLARE v_runoff_coeff DECIMAL(3,2);
    DECLARE v_tank_capacity INT;
    DECLARE v_building_city VARCHAR(100);
    DECLARE done INT DEFAULT FALSE;
    DECLARE v_record_date DATE;
    DECLARE v_rainfall_mm DECIMAL(6,2);
    DECLARE v_estimated DECIMAL(12,2);
    DECLARE v_actual DECIMAL(12,2);
    DECLARE v_overflow DECIMAL(12,2);
    DECLARE v_cumulative DECIMAL(12,2) DEFAULT 0;
    
    DECLARE cur CURSOR FOR
        SELECT rr.`record_date`, rr.`rainfall_mm`
        FROM `rainfall_records` rr
        JOIN `installations` i ON rr.`city` = (SELECT b.`city` FROM `buildings` b WHERE b.`building_id` = i.`building_id`)
        WHERE i.`installation_id` = p_installation_id
        AND rr.`record_date` BETWEEN p_start_date AND p_end_date
        ORDER BY rr.`record_date`;
    
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;
    
    SELECT ca.`area_sqm`, ca.`runoff_coefficient`, t.`capacity_litres`, b.`city`
    INTO v_catchment_area, v_runoff_coeff, v_tank_capacity, v_building_city
    FROM `installations` i
    JOIN `catchment_areas` ca ON i.`catchment_id` = ca.`catchment_id`
    JOIN `tanks` t ON i.`tank_id` = t.`tank_id`
    JOIN `buildings` b ON i.`building_id` = b.`building_id`
    WHERE i.`installation_id` = p_installation_id;
    
    OPEN cur;
    
    read_loop: LOOP
        FETCH cur INTO v_record_date, v_rainfall_mm;
        IF done THEN
            LEAVE read_loop;
        END IF;
        
        SET v_estimated = v_rainfall_mm * v_catchment_area * v_runoff_coeff * 0.85;
        
        SET v_cumulative = v_cumulative + v_estimated;
        
        IF v_cumulative > v_tank_capacity THEN
            SET v_overflow = v_cumulative - v_tank_capacity;
            SET v_actual = v_tank_capacity;
            SET v_cumulative = v_tank_capacity;
        ELSE
            SET v_overflow = 0;
            SET v_actual = v_cumulative;
        END IF;
        
        INSERT INTO `water_collection` (`installation_id`, `record_date`, `rainfall_mm`, `estimated_litres`, `overflow_litres`, `actual_litres`)
        VALUES (p_installation_id, v_record_date, v_rainfall_mm, v_estimated, v_overflow, v_actual)
        ON DUPLICATE KEY UPDATE
            `rainfall_mm` = VALUES(`rainfall_mm`),
            `estimated_litres` = VALUES(`estimated_litres`),
            `overflow_litres` = VALUES(`overflow_litres`),
            `actual_litres` = VALUES(`actual_litres`);
    END LOOP;
    
    CLOSE cur;
END //

DROP PROCEDURE IF EXISTS `mark_maintenance_done`//
CREATE PROCEDURE `mark_maintenance_done`(
    IN p_maintenance_id INT,
    IN p_next_due_date DATE
)
BEGIN
    UPDATE `maintenance`
    SET `next_due_date` = p_next_due_date
    WHERE `maintenance_id` = p_maintenance_id;
END //

DELIMITER //

DROP TRIGGER IF EXISTS `trg_cap_collected_water`//
CREATE TRIGGER `trg_cap_collected_water`
BEFORE INSERT ON `water_collection`
FOR EACH ROW
BEGIN
    DECLARE v_tank_capacity INT;
    DECLARE v_previous_actual DECIMAL(12,2) DEFAULT 0;
    DECLARE v_cumulative DECIMAL(12,2);
    
    SELECT t.`capacity_litres`
    INTO v_tank_capacity
    FROM `installations` i
    JOIN `tanks` t ON i.`tank_id` = t.`tank_id`
    WHERE i.`installation_id` = NEW.`installation_id`;
    
    SELECT COALESCE(SUM(`actual_litres`), 0)
    INTO v_previous_actual
    FROM `water_collection`
    WHERE `installation_id` = NEW.`installation_id`
    AND `record_date` < NEW.`record_date`;
    
    SET v_cumulative = v_previous_actual + NEW.`estimated_litres`;
    
    IF v_cumulative > v_tank_capacity THEN
        SET NEW.`overflow_litres` = v_cumulative - v_tank_capacity;
        SET NEW.`actual_litres` = v_tank_capacity;
    ELSE
        SET NEW.`overflow_litres` = 0;
        SET NEW.`actual_litres` = v_cumulative;
    END IF;
END //

DELIMITER ;

SET FOREIGN_KEY_CHECKS = 1;