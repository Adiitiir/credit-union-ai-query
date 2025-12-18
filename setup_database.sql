-- =====================================================
-- CREDIT UNION LOAN DATABASE - DUMMY DATA SETUP
-- =====================================================
-- This creates a realistic loan portfolio database similar to production
-- Safe for testing AI query system with master views

USE master;
GO

-- Drop database if exists
IF EXISTS (SELECT name FROM sys.databases WHERE name = 'CreditUnion_Demo')
BEGIN
    ALTER DATABASE CreditUnion_Demo SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE CreditUnion_Demo;
END
GO

-- Create database
CREATE DATABASE CreditUnion_Demo;
GO

USE CreditUnion_Demo;
GO

-- =====================================================
-- REFERENCE/LOOKUP TABLES
-- =====================================================

-- Loan Types Reference
CREATE TABLE ref_LoanTypes (
    LoanTypeID VARCHAR(10) PRIMARY KEY,
    LoanDescription VARCHAR(50) NOT NULL,
    GeneralCategory VARCHAR(50),
    BalanceSheetCategory VARCHAR(100)
);

INSERT INTO ref_LoanTypes VALUES
('1001', 'NEW AUTO', 'Autos', '410. Automobile - New Direct'),
('1002', 'USED AUTO', 'Autos', '420. Automobile - Used Direct'),
('1017', 'DD USED AUTO', 'Autos', '550. Automobile - Used Indirect'),
('2005', 'RECREATIONAL VEHICLE', 'Recreation', '520. Recreational Vehicle'),
('3010', 'HOME EQUITY LOAN', 'Real Estate', '710. Real Estate - 2nd TD - HELOC'),
('3020', 'FIRST MORTGAGE', 'Real Estate', '700. Real Estate - 1st TD'),
('5002', 'LINE OF CREDIT', 'Unsecured', '310. Unsecured - LOC'),
('5010', 'PERSONAL LOAN', 'Unsecured', '320. Unsecured - Personal'),
('6001', 'CREDIT CARD', 'Credit Cards', '330. Credit Cards');

-- Branch Reference
CREATE TABLE ref_Branches (
    BranchID INT PRIMARY KEY,
    BranchName VARCHAR(100) NOT NULL,
    City VARCHAR(50),
    State VARCHAR(2)
);

INSERT INTO ref_Branches VALUES
(0, 'ARROWHEAD CREDIT UNION', 'San Bernardino', 'CA'),
(1, 'MAIN BRANCH', 'San Bernardino', 'CA'),
(2, 'HIGHLAND BRANCH', 'Highland', 'CA'),
(3, 'REDLANDS BRANCH', 'Redlands', 'CA'),
(4, 'RANCHO BRANCH', 'Rancho Cucamonga', 'CA');

-- Credit Score Tiers
CREATE TABLE ref_CreditTiers (
    TierNumber INT PRIMARY KEY,
    TierLetter VARCHAR(5),
    MinFICO INT,
    MaxFICO INT,
    Description VARCHAR(100)
);

INSERT INTO ref_CreditTiers VALUES
(1, 'A+', 725, 900, 'Excellent Credit'),
(2, 'A', 690, 724, 'Good Credit'),
(3, 'B', 660, 689, 'Fair Credit'),
(4, 'C', 620, 659, 'Subprime'),
(5, 'D', 580, 619, 'Deep Subprime'),
(9999, 'NA', 0, 0, 'Not Applicable/No Score');

-- Delinquency Buckets
CREATE TABLE ref_DQBuckets (
    BucketCode VARCHAR(20) PRIMARY KEY,
    MinDays INT,
    MaxDays INT,
    Description VARCHAR(50),
    SeverityLevel INT
);

INSERT INTO ref_DQBuckets VALUES
('CURRENT', 0, 0, 'Current', 0),
('1-29', 1, 29, '1-29 Days Past Due', 1),
('30-59', 30, 59, '30-59 Days Past Due', 2),
('60-89', 60, 89, '60-89 Days Past Due', 3),
('90-119', 90, 119, '90-119 Days Past Due', 4),
('120-179', 120, 179, '120-179 Days Past Due', 5),
('180-359', 180, 359, '180-359 Days Past Due', 6),
('360-9999', 360, 9999, '360+ Days Past Due', 7);

-- =====================================================
-- MAIN LOANS TABLE
-- =====================================================

CREATE TABLE loans_main (
    LoanID BIGINT IDENTITY(1,1) PRIMARY KEY,
    AccountNumber VARCHAR(20) NOT NULL,
    LoanSuffix VARCHAR(10) NOT NULL,
    LoanTypeID VARCHAR(10) NOT NULL,
    CollateralCode VARCHAR(10),
    
    -- Financial Details
    Balance DECIMAL(18,2) DEFAULT 0,
    OriginalBalance DECIMAL(18,2),
    CreditLimit DECIMAL(18,2),
    InterestRate DECIMAL(8,4),
    Payment DECIMAL(18,2),
    
    -- Interest Tracking
    InterestYTD DECIMAL(18,2) DEFAULT 0,
    InterestLastYear DECIMAL(18,2) DEFAULT 0,
    InterestFromOpen DECIMAL(18,2) DEFAULT 0,
    
    -- Dates
    LoanOpenDate DATE NOT NULL,
    LoanCloseDate DATE,
    LastPaymentDate DATE,
    DueDate DATE,
    
    -- Status
    IsClosed BIT DEFAULT 0,
    IsChargedOff BIT DEFAULT 0,
    ChargeOffDate DATE,
    ChargeOffAmount DECIMAL(18,2),
    
    -- Delinquency
    DQDays INT DEFAULT 0,
    DQBucket VARCHAR(20) DEFAULT 'CURRENT',
    DQNoticeDate DATE,
    
    -- Credit Info
    FICOScore INT,
    TierNumber INT,
    
    -- References
    CreatedByUser INT,
    CreatedAtBranch INT,
    PurposeCode VARCHAR(10),
    Reference VARCHAR(50),
    
    -- Counts
    PaymentCount INT DEFAULT 0,
    
    CONSTRAINT FK_LoanType FOREIGN KEY (LoanTypeID) REFERENCES ref_LoanTypes(LoanTypeID),
    CONSTRAINT FK_Branch FOREIGN KEY (CreatedAtBranch) REFERENCES ref_Branches(BranchID),
    CONSTRAINT FK_CreditTier FOREIGN KEY (TierNumber) REFERENCES ref_CreditTiers(TierNumber),
    CONSTRAINT FK_DQBucket FOREIGN KEY (DQBucket) REFERENCES ref_DQBuckets(BucketCode)
);

-- =====================================================
-- INSERT SAMPLE DATA (Realistic Loan Portfolio)
-- =====================================================

-- Set identity insert off for now
SET IDENTITY_INSERT loans_main OFF;

-- Active Auto Loans
INSERT INTO loans_main (AccountNumber, LoanSuffix, LoanTypeID, CollateralCode, Balance, OriginalBalance, CreditLimit, 
                        InterestRate, Payment, InterestYTD, InterestFromOpen, LoanOpenDate, LastPaymentDate, DueDate,
                        IsClosed, DQDays, DQBucket, FICOScore, TierNumber, CreatedAtBranch, PaymentCount)
VALUES
-- Excellent credit auto loans (current)
('0000100001', '01', '1001', '200', 18543.25, 32000.00, NULL, 4.99, 625.50, 1245.80, 2890.45, '2023-01-15', '2024-11-15', '2024-12-15', 0, 0, 'CURRENT', 785, 1, 1, 23),
('0000100002', '01', '1001', '200', 25678.90, 45000.00, NULL, 3.99, 845.75, 1678.30, 3245.60, '2022-06-20', '2024-11-20', '2024-12-20', 0, 0, 'CURRENT', 812, 1, 2, 30),
('0000100003', '02', '1002', '210', 12345.67, 18500.00, NULL, 5.49, 385.20, 890.45, 1234.90, '2023-09-10', '2024-11-10', '2024-12-10', 0, 0, 'CURRENT', 745, 1, 1, 15),

-- Good credit auto loans (some past due)
('0000100004', '01', '1001', '200', 22890.50, 35000.00, NULL, 6.25, 715.40, 1450.20, 2678.90, '2023-03-05', '2024-10-05', '2024-12-05', 0, 35, '30-59', 698, 2, 3, 21),
('0000100005', '03', '1002', '210', 9876.54, 15000.00, NULL, 6.99, 325.80, 678.90, 1123.45, '2024-02-28', '2024-11-28', '2024-12-28', 0, 0, 'CURRENT', 702, 2, 2, 10),

-- Fair credit auto loans (higher rates, some delinquent)
('0000100006', '01', '1017', '210', 16543.21, 22000.00, NULL, 8.99, 495.60, 1234.50, 1890.75, '2023-07-12', '2024-09-12', '2024-12-12', 0, 92, '90-119', 672, 3, 4, 17),
('0000100007', '02', '1002', '210', 8234.56, 12500.00, NULL, 9.49, 278.90, 567.80, 945.30, '2024-05-20', '2024-11-20', '2024-12-20', 0, 0, 'CURRENT', 665, 3, 1, 7),

-- Lines of Credit (revolving)
('0000200001', '60', '5002', '160', 4567.89, 10000.00, 10000.00, 13.99, 125.00, 456.78, 1234.56, '2020-01-15', '2024-11-01', '2025-01-01', 0, 0, 'CURRENT', 795, 1, 1, 58),
('0000200002', '60', '5002', '160', 7890.12, 15000.00, 15000.00, 14.99, 200.00, 789.45, 2345.67, '2019-06-20', '2024-11-05', '2025-01-05', 0, 0, 'CURRENT', 756, 1, 2, 66),
('0000200003', '60', '5002', '160', 9234.50, 12000.00, 12000.00, 15.99, 250.00, 923.45, 3456.78, '2021-03-10', '2024-10-10', '2024-12-10', 0, 62, '60-89', 688, 2, 3, 44),
('0000200004', '60', '5002', '160', 3456.78, 8000.00, 8000.00, 16.99, 100.00, 345.67, 1567.89, '2022-11-01', '2024-11-15', '2025-01-15', 0, 0, 'CURRENT', 715, 1, 1, 26),

-- Home Equity Loans (larger balances)
('0000300001', '02', '3010', '840', 125678.90, 150000.00, 150000.00, 5.75, 1250.00, 6234.50, 15678.90, '2021-04-15', '2024-11-15', '2024-12-15', 0, 0, 'CURRENT', 802, 1, 1, 44),
('0000300002', '02', '3010', '840', 87543.21, 125000.00, 125000.00, 6.25, 950.00, 4567.80, 12345.60, '2022-08-20', '2024-11-20', '2024-12-20', 0, 0, 'CURRENT', 778, 1, 2, 28),
('0000300003', '03', '3020', '850', 234567.89, 275000.00, NULL, 4.25, 1875.50, 10234.50, 25678.90, '2020-02-01', '2024-11-01', '2024-12-01', 0, 0, 'CURRENT', 825, 1, 1, 59),

-- Personal Loans
('0000400001', '05', '5010', '999', 5678.90, 8000.00, NULL, 11.99, 245.30, 567.89, 1234.56, '2023-06-15', '2024-11-15', '2024-12-15', 0, 0, 'CURRENT', 725, 1, 2, 18),
('0000400002', '05', '5010', '999', 3456.78, 5000.00, NULL, 12.99, 178.90, 345.67, 789.12, '2024-03-20', '2024-11-20', '2024-12-20', 0, 0, 'CURRENT', 695, 2, 3, 9),
('0000400003', '05', '5010', '999', 2345.67, 4000.00, NULL, 14.99, 145.60, 234.56, 567.89, '2024-07-10', '2024-10-10', '2024-12-10', 0, 62, '60-89', 648, 4, 4, 5),

-- RV Loans
('0000500001', '02', '2005', '118', 45678.90, 65000.00, NULL, 6.99, 875.50, 2345.67, 5678.90, '2022-05-15', '2024-11-15', '2024-12-15', 0, 0, 'CURRENT', 752, 1, 1, 31),
('0000500002', '02', '2005', '118', 32145.60, 48000.00, NULL, 7.49, 685.30, 1678.90, 3890.45, '2023-02-28', '2024-11-28', '2024-12-28', 0, 0, 'CURRENT', 718, 1, 2, 22),

-- Closed/Paid Off Loans
('0000600001', '01', '1001', '200', 0.00, 28000.00, NULL, 5.49, 0.00, 0.00, 3456.78, '2020-03-15', '2024-09-15', NULL, 1, 0, 'CURRENT', 765, 1, 1, 54),
('0000600002', '60', '5002', '160', 0.00, 5000.00, 5000.00, 14.99, 0.00, 0.00, 1234.56, '2018-06-20', '2024-08-20', NULL, 1, 0, 'CURRENT', 742, 1, 2, 74),
('0000600003', '05', '5010', '999', 0.00, 3500.00, NULL, 13.99, 0.00, 0.00, 678.90, '2022-01-10', '2024-07-10', NULL, 1, 0, 'CURRENT', 728, 1, 3, 31),

-- Charged Off Loans (bad debt)
('0000700001', '01', '1002', '210', 8456.78, 12000.00, NULL, 9.99, 0.00, 0.00, 1456.78, '2022-11-15', '2023-08-15', NULL, 1, 450, '360-9999', 615, 4, 4, 9),
('0000700002', '60', '5002', '160', 4567.89, 7500.00, 7500.00, 15.99, 0.00, 0.00, 987.65, '2021-04-20', '2023-05-20', NULL, 1, 580, '360-9999', 592, 5, 3, 14);

-- Update charged off loans
UPDATE loans_main 
SET IsChargedOff = 1, ChargeOffDate = '2024-02-15', ChargeOffAmount = Balance
WHERE AccountNumber IN ('0000700001', '0000700002');

GO

-- =====================================================
-- CREATE MASTER VIEWS FOR CONSISTENT REPORTING
-- =====================================================

-- View 1: Active Loans Summary
CREATE VIEW vw_ActiveLoans AS
SELECT 
    l.AccountNumber,
    l.LoanSuffix,
    lt.LoanDescription,
    lt.GeneralCategory,
    lt.BalanceSheetCategory,
    l.Balance,
    l.OriginalBalance,
    l.CreditLimit,
    l.InterestRate,
    l.Payment,
    l.LoanOpenDate,
    l.DueDate,
    l.LastPaymentDate,
    l.PaymentCount,
    l.DQDays,
    db.Description AS DelinquencyStatus,
    db.SeverityLevel AS DelinquencySeverity,
    l.FICOScore,
    ct.TierLetter AS CreditTier,
    ct.Description AS CreditTierDescription,
    b.BranchName,
    b.City AS BranchCity,
    -- Calculated Fields
    (l.OriginalBalance - l.Balance) AS PrincipalPaid,
    CASE 
        WHEN l.OriginalBalance > 0 
        THEN CAST((l.Balance / l.OriginalBalance * 100) AS DECIMAL(5,2))
        ELSE 0 
    END AS PercentRemaining,
    DATEDIFF(MONTH, l.LoanOpenDate, GETDATE()) AS MonthsOpen,
    CASE 
        WHEN l.DQDays = 0 THEN 'Current'
        WHEN l.DQDays BETWEEN 1 AND 29 THEN 'Early Stage'
        WHEN l.DQDays BETWEEN 30 AND 89 THEN 'Moderate Risk'
        WHEN l.DQDays >= 90 THEN 'High Risk'
    END AS RiskCategory
FROM loans_main l
INNER JOIN ref_LoanTypes lt ON l.LoanTypeID = lt.LoanTypeID
INNER JOIN ref_Branches b ON l.CreatedAtBranch = b.BranchID
INNER JOIN ref_CreditTiers ct ON l.TierNumber = ct.TierNumber
INNER JOIN ref_DQBuckets db ON l.DQBucket = db.BucketCode
WHERE l.IsClosed = 0 AND l.IsChargedOff = 0;
GO

-- View 2: Portfolio Summary by Loan Type
CREATE VIEW vw_PortfolioByLoanType AS
SELECT 
    lt.GeneralCategory,
    lt.LoanDescription,
    COUNT(*) AS TotalLoans,
    SUM(l.Balance) AS TotalBalance,
    AVG(l.Balance) AS AverageBalance,
    AVG(l.InterestRate) AS AverageRate,
    SUM(CASE WHEN l.DQDays > 0 THEN 1 ELSE 0 END) AS DelinquentLoans,
    SUM(CASE WHEN l.DQDays > 0 THEN l.Balance ELSE 0 END) AS DelinquentBalance,
    CAST(SUM(CASE WHEN l.DQDays > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(5,2)) AS DelinquencyRate
FROM loans_main l
INNER JOIN ref_LoanTypes lt ON l.LoanTypeID = lt.LoanTypeID
WHERE l.IsClosed = 0 AND l.IsChargedOff = 0
GROUP BY lt.GeneralCategory, lt.LoanDescription;
GO

-- View 3: Delinquency Report
CREATE VIEW vw_DelinquencyReport AS
SELECT 
    db.Description AS DelinquencyBucket,
    db.SeverityLevel,
    COUNT(*) AS LoanCount,
    SUM(l.Balance) AS TotalBalance,
    AVG(l.Balance) AS AverageBalance,
    lt.GeneralCategory,
    AVG(l.InterestRate) AS AvgInterestRate,
    AVG(l.FICOScore) AS AvgFICOScore
FROM loans_main l
INNER JOIN ref_DQBuckets db ON l.DQBucket = db.BucketCode
INNER JOIN ref_LoanTypes lt ON l.LoanTypeID = lt.LoanTypeID
WHERE l.IsClosed = 0 AND l.IsChargedOff = 0 AND l.DQDays > 0
GROUP BY db.Description, db.SeverityLevel, lt.GeneralCategory;
GO

-- View 4: Credit Tier Performance
CREATE VIEW vw_CreditTierPerformance AS
SELECT 
    ct.TierLetter,
    ct.Description AS TierDescription,
    COUNT(*) AS TotalLoans,
    SUM(l.Balance) AS TotalBalance,
    AVG(l.InterestRate) AS AvgInterestRate,
    AVG(l.FICOScore) AS AvgFICOScore,
    SUM(CASE WHEN l.DQDays > 0 THEN 1 ELSE 0 END) AS DelinquentCount,
    CAST(SUM(CASE WHEN l.DQDays > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS DECIMAL(5,2)) AS DelinquencyRate,
    SUM(l.InterestYTD) AS TotalInterestYTD
FROM loans_main l
INNER JOIN ref_CreditTiers ct ON l.TierNumber = ct.TierNumber
WHERE l.IsClosed = 0 AND l.IsChargedOff = 0 AND ct.TierNumber != 9999
GROUP BY ct.TierLetter, ct.Description, ct.TierNumber
ORDER BY ct.TierNumber;
GO

-- View 5: Branch Performance
CREATE VIEW vw_BranchPerformance AS
SELECT 
    b.BranchName,
    b.City,
    COUNT(*) AS TotalLoans,
    SUM(l.Balance) AS TotalBalance,
    AVG(l.Balance) AS AvgBalance,
    SUM(l.InterestYTD) AS InterestIncomeYTD,
    SUM(CASE WHEN l.DQDays > 0 THEN 1 ELSE 0 END) AS DelinquentLoans,
    CAST(SUM(CASE WHEN l.DQDays > 0 THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS DelinquencyRate
FROM loans_main l
INNER JOIN ref_Branches b ON l.CreatedAtBranch = b.BranchID
WHERE l.IsClosed = 0 AND l.IsChargedOff = 0
GROUP BY b.BranchName, b.City;
GO

-- View 6: Monthly Payment Schedule
CREATE VIEW vw_PaymentSchedule AS
SELECT 
    l.AccountNumber,
    l.LoanSuffix,
    lt.LoanDescription,
    l.Balance,
    l.Payment,
    l.DueDate,
    l.LastPaymentDate,
    DATEDIFF(DAY, l.LastPaymentDate, GETDATE()) AS DaysSinceLastPayment,
    l.DQDays,
    db.Description AS DelinquencyStatus,
    b.BranchName,
    CASE 
        WHEN l.DueDate < GETDATE() THEN 'Overdue'
        WHEN l.DueDate = CAST(GETDATE() AS DATE) THEN 'Due Today'
        WHEN l.DueDate BETWEEN DATEADD(DAY, 1, GETDATE()) AND DATEADD(DAY, 7, GETDATE()) THEN 'Due This Week'
        ELSE 'Future'
    END AS PaymentStatus
FROM loans_main l
INNER JOIN ref_LoanTypes lt ON l.LoanTypeID = lt.LoanTypeID
INNER JOIN ref_Branches b ON l.CreatedAtBranch = b.BranchID
INNER JOIN ref_DQBuckets db ON l.DQBucket = db.BucketCode
WHERE l.IsClosed = 0 AND l.IsChargedOff = 0;
GO

-- View 7: Executive Dashboard Summary
CREATE VIEW vw_ExecutiveDashboard AS
SELECT 
    (SELECT COUNT(*) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0) AS TotalActiveLoans,
    (SELECT SUM(Balance) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0) AS TotalPortfolioBalance,
    (SELECT AVG(InterestRate) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0) AS AvgInterestRate,
    (SELECT SUM(InterestYTD) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0) AS TotalInterestIncomeYTD,
    (SELECT COUNT(*) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0 AND DQDays > 0) AS TotalDelinquentLoans,
    (SELECT SUM(Balance) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0 AND DQDays > 0) AS TotalDelinquentBalance,
    (SELECT CAST(COUNT(*) * 100.0 / NULLIF((SELECT COUNT(*) FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0), 0) AS DECIMAL(5,2))
     FROM loans_main WHERE IsClosed = 0 AND IsChargedOff = 0 AND DQDays > 0) AS DelinquencyRate,
    (SELECT COUNT(*) FROM loans_main WHERE IsChargedOff = 1) AS TotalChargedOffLoans,
    (SELECT SUM(ChargeOffAmount) FROM loans_main WHERE IsChargedOff = 1) AS TotalChargeOffAmount;
GO

PRINT 'Database setup complete! Master views created successfully.';
PRINT '';
PRINT 'Available Views for AI Query System:';
PRINT '  - vw_ActiveLoans: All active loan details';
PRINT '  - vw_PortfolioByLoanType: Portfolio summary by loan type';
PRINT '  - vw_DelinquencyReport: Delinquency analysis';
PRINT '  - vw_CreditTierPerformance: Performance by credit tier';
PRINT '  - vw_BranchPerformance: Performance by branch';
PRINT '  - vw_PaymentSchedule: Payment schedule and due dates';
PRINT '  - vw_ExecutiveDashboard: High-level executive summary';
GO
