Translate this COBOL program to Python 3.12.
The Python program must produce exactly the same output file, byte for byte,
for any input file. Use only the standard library.
Read the input path from the environment variable LOANIN and the output path
from LOANOUT. Reply with one Python code block and nothing else.

       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOANCALC.
      *----------------------------------------------------------------
      * LOAN AMORTISATION BATCH.
      * READS ONE LOAN PER LINE FROM LOANIN, WRITES TO LOANOUT:
      *   ONE "H" LINE PER LOAN (STATUS, PAYMENT, TOTALS)
      *   ONE "D" LINE PER INSTALMENT OF AN ACCEPTED LOAN.
      *----------------------------------------------------------------
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT LOAN-IN  ASSIGN TO LOANIN
               ORGANIZATION IS LINE SEQUENTIAL.
           SELECT LOAN-OUT ASSIGN TO LOANOUT
               ORGANIZATION IS LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  LOAN-IN.
       01  LOAN-REC.
           05  LN-ID              PIC X(06).
           05  LN-AMOUNT          PIC 9(09)V99.
           05  LN-RATE            PIC 9(02)V9(04).
           05  LN-TERM            PIC 9(03).
           05  LN-DEFER           PIC 9(02).
           05  LN-INS-RATE        PIC 9(01)V9(04).
           05  LN-START.
               10  LN-START-YYYY  PIC 9(04).
               10  LN-START-MM    PIC 9(02).
               10  LN-START-DD    PIC 9(02).
       FD  LOAN-OUT.
       01  OUT-REC                PIC X(80).
       WORKING-STORAGE SECTION.
       01  WS-FLAGS.
           05  WS-EOF             PIC X       VALUE "N".
           05  WS-STATUS          PIC 9(02)   VALUE ZERO.
       01  WS-CALC.
           05  WS-MONTH-RATE      PIC 9V9(08) COMP-3.
           05  WS-FACTOR          PIC 9(06)V9(09) COMP-3.
           05  WS-PAYMENT         PIC 9(09)V99 COMP-3.
           05  WS-INSURANCE       PIC 9(07)V99 COMP-3.
           05  WS-BALANCE         PIC S9(09)V99 COMP-3.
           05  WS-INTEREST        PIC 9(09)V99 COMP-3.
           05  WS-PRINCIPAL       PIC S9(09)V99 COMP-3.
           05  WS-TOT-INTEREST    PIC 9(09)V99 COMP-3.
           05  WS-TOT-INSURANCE   PIC 9(09)V99 COMP-3.
           05  WS-TOT-PAID        PIC 9(10)V99 COMP-3.
       01  WS-COUNTERS.
           05  WS-N               PIC 9(03)   COMP-3.
           05  WS-I               PIC 9(03)   COMP-3.
           05  WS-AMORT-TERM      PIC 9(03)   COMP-3.
       01  WS-DATE-WORK.
           05  WS-YYYY            PIC 9(04).
           05  WS-MM              PIC 9(02).
           05  WS-DD              PIC 9(02).
           05  WS-LAST-DAY        PIC 9(02).
           05  WS-QUOT            PIC 9(04).
           05  WS-REM-4           PIC 9(03).
           05  WS-REM-100         PIC 9(03).
           05  WS-REM-400         PIC 9(03).
       01  WS-MONTH-TABLE         PIC X(24)
               VALUE "312831303130313130313031".
       01  WS-MONTH-DAYS REDEFINES WS-MONTH-TABLE.
           05  WS-DAYS            PIC 9(02)   OCCURS 12 TIMES.
       01  OUT-HEAD.
           05  OH-TYPE            PIC X       VALUE "H".
           05  OH-ID              PIC X(06).
           05  OH-STATUS          PIC 9(02).
           05  OH-PAYMENT         PIC 9(09)V99.
           05  OH-INSURANCE       PIC 9(07)V99.
           05  OH-TOT-INTEREST    PIC 9(09)V99.
           05  OH-TOT-INSURANCE   PIC 9(09)V99.
           05  OH-TOT-PAID        PIC 9(10)V99.
       01  OUT-DETAIL.
           05  OD-TYPE            PIC X       VALUE "D".
           05  OD-ID              PIC X(06).
           05  OD-NUMBER          PIC 9(03).
           05  OD-DATE.
               10  OD-YYYY        PIC 9(04).
               10  OD-MM          PIC 9(02).
               10  OD-DD          PIC 9(02).
           05  OD-INTEREST        PIC 9(09)V99.
           05  OD-PRINCIPAL       PIC 9(09)V99.
           05  OD-INSURANCE       PIC 9(07)V99.
           05  OD-BALANCE         PIC 9(09)V99.
       PROCEDURE DIVISION.
       0000-MAIN.
           OPEN INPUT LOAN-IN OUTPUT LOAN-OUT.
           PERFORM 1000-READ.
           PERFORM 2000-PROCESS UNTIL WS-EOF = "Y".
           CLOSE LOAN-IN LOAN-OUT.
           STOP RUN.
       1000-READ.
           READ LOAN-IN AT END MOVE "Y" TO WS-EOF.
       2000-PROCESS.
           PERFORM 2100-VALIDATE.
           MOVE ZERO TO WS-PAYMENT WS-INSURANCE WS-TOT-INTEREST
                        WS-TOT-INSURANCE WS-TOT-PAID.
           IF WS-STATUS = ZERO
               PERFORM 3000-COMPUTE-PAYMENT
      *        FIRST PASS: TOTALS ONLY, THE HEADER COMES FIRST.
               PERFORM 4000-SCHEDULE
           END-IF.
           PERFORM 5000-WRITE-HEAD.
           IF WS-STATUS = ZERO
               MOVE "D" TO OD-TYPE
               PERFORM 4000-SCHEDULE
           END-IF.
           PERFORM 1000-READ.
       2100-VALIDATE.
           MOVE ZERO TO WS-STATUS.
           MOVE SPACE TO OD-TYPE.
           IF LN-AMOUNT NOT NUMERIC OR LN-RATE NOT NUMERIC
              OR LN-TERM NOT NUMERIC OR LN-DEFER NOT NUMERIC
              OR LN-INS-RATE NOT NUMERIC OR LN-START NOT NUMERIC
               MOVE 10 TO WS-STATUS
           ELSE IF LN-AMOUNT < 100 OR LN-AMOUNT > 5000000
               MOVE 20 TO WS-STATUS
           ELSE IF LN-RATE > 20 OR LN-INS-RATE > 5
               MOVE 25 TO WS-STATUS
           ELSE IF LN-TERM < 1 OR LN-TERM > 360
               MOVE 30 TO WS-STATUS
           ELSE IF LN-DEFER NOT < LN-TERM
               MOVE 40 TO WS-STATUS
           ELSE IF LN-START-YYYY < 1950 OR LN-START-YYYY > 2099
              OR LN-START-MM < 1 OR LN-START-MM > 12
               MOVE 50 TO WS-STATUS
           ELSE
               MOVE LN-START-YYYY TO WS-YYYY
               MOVE LN-START-MM TO WS-MM
               PERFORM 6100-LAST-DAY
               IF LN-START-DD < 1 OR LN-START-DD > WS-LAST-DAY
                   MOVE 50 TO WS-STATUS.
       3000-COMPUTE-PAYMENT.
           COMPUTE WS-MONTH-RATE = LN-RATE / 1200.
           COMPUTE WS-AMORT-TERM = LN-TERM - LN-DEFER.
           IF WS-MONTH-RATE = ZERO
               COMPUTE WS-PAYMENT ROUNDED = LN-AMOUNT / WS-AMORT-TERM
           ELSE
               MOVE 1 TO WS-FACTOR
               PERFORM VARYING WS-I FROM 1 BY 1
                         UNTIL WS-I > WS-AMORT-TERM
                   COMPUTE WS-FACTOR =
                       WS-FACTOR * (1 + WS-MONTH-RATE)
               END-PERFORM
               COMPUTE WS-PAYMENT ROUNDED =
                   LN-AMOUNT * WS-MONTH-RATE * WS-FACTOR
                   / (WS-FACTOR - 1)
           END-IF.
           COMPUTE WS-INSURANCE ROUNDED =
               LN-AMOUNT * LN-INS-RATE / 1200.
       4000-SCHEDULE.
           MOVE LN-AMOUNT TO WS-BALANCE.
           MOVE LN-START-YYYY TO WS-YYYY.
           MOVE LN-START-MM TO WS-MM.
           PERFORM 4100-INSTALMENT VARYING WS-N FROM 1 BY 1
               UNTIL WS-N > LN-TERM.
       4100-INSTALMENT.
           PERFORM 6000-NEXT-DUE-DATE.
           COMPUTE WS-INTEREST ROUNDED = WS-BALANCE * WS-MONTH-RATE.
           IF WS-N NOT > LN-DEFER
               MOVE ZERO TO WS-PRINCIPAL
           ELSE IF WS-N = LN-TERM
               MOVE WS-BALANCE TO WS-PRINCIPAL
           ELSE
               COMPUTE WS-PRINCIPAL = WS-PAYMENT - WS-INTEREST
               IF WS-PRINCIPAL > WS-BALANCE
                   MOVE WS-BALANCE TO WS-PRINCIPAL.
           SUBTRACT WS-PRINCIPAL FROM WS-BALANCE.
           IF OD-TYPE = "D"
               PERFORM 5100-WRITE-DETAIL
           ELSE
               ADD WS-INTEREST TO WS-TOT-INTEREST
               ADD WS-INSURANCE TO WS-TOT-INSURANCE
               COMPUTE WS-TOT-PAID = WS-TOT-PAID + WS-INTEREST
                   + WS-PRINCIPAL + WS-INSURANCE
           END-IF.
       5000-WRITE-HEAD.
           MOVE LN-ID TO OH-ID.
           MOVE WS-STATUS TO OH-STATUS.
           MOVE WS-PAYMENT TO OH-PAYMENT.
           MOVE WS-INSURANCE TO OH-INSURANCE.
           MOVE WS-TOT-INTEREST TO OH-TOT-INTEREST.
           MOVE WS-TOT-INSURANCE TO OH-TOT-INSURANCE.
           MOVE WS-TOT-PAID TO OH-TOT-PAID.
           WRITE OUT-REC FROM OUT-HEAD.
       5100-WRITE-DETAIL.
           MOVE LN-ID TO OD-ID.
           MOVE WS-N TO OD-NUMBER.
           MOVE WS-YYYY TO OD-YYYY.
           MOVE WS-MM TO OD-MM.
           MOVE WS-DD TO OD-DD.
           MOVE WS-INTEREST TO OD-INTEREST.
           MOVE WS-PRINCIPAL TO OD-PRINCIPAL.
           MOVE WS-INSURANCE TO OD-INSURANCE.
           MOVE WS-BALANCE TO OD-BALANCE.
           WRITE OUT-REC FROM OUT-DETAIL.
       6000-NEXT-DUE-DATE.
           ADD 1 TO WS-MM.
           IF WS-MM > 12
               MOVE 1 TO WS-MM
               ADD 1 TO WS-YYYY
           END-IF.
           PERFORM 6100-LAST-DAY.
           IF LN-START-DD > WS-LAST-DAY
               MOVE WS-LAST-DAY TO WS-DD
           ELSE
               MOVE LN-START-DD TO WS-DD
           END-IF.
       6100-LAST-DAY.
           MOVE WS-DAYS (WS-MM) TO WS-LAST-DAY.
           IF WS-MM = 2
               DIVIDE WS-YYYY BY 4 GIVING WS-QUOT
                   REMAINDER WS-REM-4
               DIVIDE WS-YYYY BY 100 GIVING WS-QUOT
                   REMAINDER WS-REM-100
               DIVIDE WS-YYYY BY 400 GIVING WS-QUOT
                   REMAINDER WS-REM-400
               IF WS-REM-4 = 0
                  AND (WS-REM-100 NOT = 0 OR WS-REM-400 = 0)
                   MOVE 29 TO WS-LAST-DAY
               END-IF
           END-IF.
