# INST427Final

***Quick Start Guide and setup instructions:*** 

1. Download the pagila.zip file and decompress it. The zip contains the following files.

| pagila_schema.sql | category.csv | language.csv |
| pagila-insert-data.sql | city.csv | payment.csv |
| release_year_update.sql | country.csv | rental.csv |
| before_additional_sakila_ | customer.csv | staff.csv | data.sql
| docker-compose.yml | |store.csv | additional_sakila_data.sql |
| film_actor.csv | query_1_result.csv | get_customer_balance.sql |
| film_category.csv | query_2_result.csv | actor.csv | 
| film.csv | query_3_result.csv | address.csv |
|inventory.csv |


2. Open pgAdmin4 and ensure that the server is connected and active.
3. In the left navigation panel, right-click on the Databases tab, click on CREATE, and Database.
4. In the pop-up, enter the Database name as pagila and click Save.
5. Ensure that auto-commit mode is on.
6. In the left navigation panel, right-click on pagila. Click the Query Tool to open a query window.
7. Open pagila-schema.sql and execute.
8. Open a second pagila query window.
9. Open pagila-insert-data.sql and execute.
10. Create an additional column within the customer table using “ALTER TABLE customer ADD COLUMN user_password text;”

