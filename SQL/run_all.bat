@echo off
REM Run from the project root: SQL\run_all.bat
set DB=khartoum_humanitarian
psql -U postgres -d %DB% -v ON_ERROR_STOP=1 -f SQL/01_Create_Tables.sql || goto :err
psql -U postgres -d %DB% -v ON_ERROR_STOP=1 -f SQL/02_Load_Data.sql || goto :err
psql -U postgres -d %DB% -v ON_ERROR_STOP=1 -f SQL/03_Build_Star_Schema.sql || goto :err
psql -U postgres -d %DB% -f SQL/SQL_Analysis.sql > SQL\SQL_Analysis_Output.txt
echo Done. Results in SQL\SQL_Analysis_Output.txt
goto :eof
:err
echo A step failed. Check the message above.
