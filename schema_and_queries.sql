
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS claims;
DROP TABLE IF EXISTS food_listings;
DROP TABLE IF EXISTS providers;
DROP TABLE IF EXISTS receivers;
CREATE TABLE providers (Provider_ID INTEGER PRIMARY KEY, Name TEXT, Type TEXT, Address TEXT, City TEXT, Contact TEXT);
CREATE TABLE receivers (Receiver_ID INTEGER PRIMARY KEY, Name TEXT, Type TEXT, City TEXT, Contact TEXT);
CREATE TABLE food_listings (Food_ID INTEGER PRIMARY KEY, Food_Name TEXT, Quantity INTEGER, Expiry_Date TEXT, Provider_ID INTEGER, Provider_Type TEXT, Location TEXT, Food_Type TEXT, Meal_Type TEXT, FOREIGN KEY (Provider_ID) REFERENCES providers(Provider_ID) ON DELETE SET NULL);
CREATE TABLE claims (Claim_ID INTEGER PRIMARY KEY, Food_ID INTEGER, Receiver_ID INTEGER, Status TEXT, Timestamp TEXT, FOREIGN KEY (Food_ID) REFERENCES food_listings(Food_ID) ON DELETE CASCADE, FOREIGN KEY (Receiver_ID) REFERENCES receivers(Receiver_ID) ON DELETE SET NULL);

-- Analysis Queries --

-- Q1: Providers & Receivers by City (SQLite)
SELECT City,
       SUM(CASE tbl WHEN 'providers' THEN cnt ELSE 0 END) AS Providers,
       SUM(CASE tbl WHEN 'receivers' THEN cnt ELSE 0 END) AS Receivers
FROM (
  SELECT City, COUNT(*) AS cnt, 'providers' AS tbl FROM providers GROUP BY City
  UNION ALL
  SELECT City, COUNT(*) AS cnt, 'receivers' AS tbl FROM receivers GROUP BY City
)
GROUP BY City
ORDER BY City;

-- Q2: Provider type contributing most food (by total quantity)
SELECT Provider_Type, SUM(Quantity) AS Total_Quantity
FROM food_listings
GROUP BY Provider_Type
ORDER BY Total_Quantity DESC;

-- Q3: Provider contacts by city
SELECT City, Name, Type, Contact
FROM providers
ORDER BY City, Name;

-- Q4: Receivers with most claims
SELECT r.Receiver_ID, r.Name, r.Type, COUNT(c.Claim_ID) AS Total_Claims
FROM receivers r
LEFT JOIN claims c ON c.Receiver_ID = r.Receiver_ID
GROUP BY r.Receiver_ID, r.Name, r.Type
ORDER BY Total_Claims DESC, r.Name;

-- Q5: Total quantity of food currently listed (all providers)
SELECT SUM(Quantity) AS Total_Quantity_Listed
FROM food_listings;

-- Q6: City with highest number of food listings
SELECT Location AS City, COUNT(*) AS Listings
FROM food_listings
GROUP BY Location
ORDER BY Listings DESC, City;

-- Q7: Most common food types
SELECT Food_Type, COUNT(*) AS Listings
FROM food_listings
GROUP BY Food_Type
ORDER BY Listings DESC, Food_Type;

-- Q8: Claims per food item
SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS Claims
FROM food_listings f
LEFT JOIN claims c ON c.Food_ID = f.Food_ID
GROUP BY f.Food_ID, f.Food_Name
ORDER BY Claims DESC, f.Food_ID;

-- Q9: Provider with highest number of completed claims
SELECT p.Provider_ID, p.Name, COUNT(*) AS Completed_Claims
FROM claims c
JOIN food_listings f ON f.Food_ID = c.Food_ID
JOIN providers p ON p.Provider_ID = f.Provider_ID
WHERE LOWER(c.Status) = 'completed'
GROUP BY p.Provider_ID, p.Name
ORDER BY Completed_Claims DESC, p.Name;

-- Q10: Claim status distribution (%)
WITH counts AS (
  SELECT LOWER(Status) AS status, COUNT(*) AS cnt
  FROM claims
  GROUP BY LOWER(Status)
),
total AS (SELECT SUM(cnt) AS tot FROM counts)
SELECT status, cnt AS count, ROUND(100.0 * cnt / (SELECT tot FROM total), 2) AS pct
FROM counts
ORDER BY count DESC;

-- Q11: Average listed quantity for claimed items per receiver
SELECT r.Receiver_ID, r.Name,
       ROUND(AVG(f.Quantity), 2) AS Avg_Quantity_of_Claimed_Items
FROM receivers r
JOIN claims c ON c.Receiver_ID = r.Receiver_ID
JOIN food_listings f ON f.Food_ID = c.Food_ID
GROUP BY r.Receiver_ID, r.Name
ORDER BY Avg_Quantity_of_Claimed_Items DESC, r.Name;

-- Q12: Most claimed meal type
SELECT f.Meal_Type, COUNT(*) AS Claim_Count
FROM claims c
JOIN food_listings f ON f.Food_ID = c.Food_ID
GROUP BY f.Meal_Type
ORDER BY Claim_Count DESC, f.Meal_Type;

-- Q13: Total quantity donated by each provider
SELECT p.Provider_ID, p.Name, SUM(f.Quantity) AS Total_Quantity_Donated
FROM providers p
JOIN food_listings f ON f.Provider_ID = p.Provider_ID
GROUP BY p.Provider_ID, p.Name
ORDER BY Total_Quantity_Donated DESC, p.Name;

-- Q14: Expired vs non-expired listings by city
WITH now AS (SELECT date('now') AS today)
SELECT Location AS City,
       SUM(CASE WHEN date(Expiry_Date) < (SELECT today FROM now) THEN 1 ELSE 0 END) AS Expired_Listings,
       SUM(CASE WHEN date(Expiry_Date) >= (SELECT today FROM now) THEN 1 ELSE 0 END) AS Active_Listings
FROM food_listings
GROUP BY Location
ORDER BY City;

-- Q15: Claim conversion rate by provider (claims/listings)
WITH l AS (
  SELECT Provider_ID, COUNT(*) AS listings
  FROM food_listings
  GROUP BY Provider_ID
),
c AS (
  SELECT f.Provider_ID, COUNT(*) AS claims
  FROM claims c
  JOIN food_listings f ON f.Food_ID = c.Food_ID
  GROUP BY f.Provider_ID
)
SELECT p.Provider_ID, p.Name,
       COALESCE(l.listings,0) AS Listings,
       COALESCE(c.claims,0) AS Claims,
       ROUND(1.0 * COALESCE(c.claims,0) / NULLIF(l.listings,0), 3) AS Conversion_Rate
FROM providers p
LEFT JOIN l ON l.Provider_ID = p.Provider_ID
LEFT JOIN c ON c.Provider_ID = p.Provider_ID
ORDER BY Conversion_Rate DESC, Claims DESC, Listings DESC, p.Name;

-- Q16: Daily claims trend
SELECT date(Timestamp) AS Claim_Date, COUNT(*) AS Claims
FROM claims
GROUP BY date(Timestamp)
ORDER BY Claim_Date;
