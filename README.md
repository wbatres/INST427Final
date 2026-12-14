# INST427 Final - DVD4U Website

<<<<<<< HEAD
**_Quick Start Guide and setup instructions:_**
=======
***Dependencies List:*** 
A list of dependencies needed to run the website; please install these to your Python environment before running Streamlit
Python Dependencies: pip install streamlit pandas sqlalchemy


***Quick Start Guide and setup instructions:*** 
>>>>>>> 55cb704b9fd94b743a5a3b243125a65877108245

1. Download the pagila.zip file and decompress it. The zip contains the following files.

| File                              | File               | File                       |
| --------------------------------- | ------------------ | -------------------------- |
| pagila_schema.sql                 | category.csv       | language.csv               |
| pagila-insert-data.sql            | city.csv           | payment.csv                |
| release_year_update.sql           | country.csv        | rental.csv                 |
| before_additional_sakila_data.sql | customer.csv       | staff.csv                  |
| docker-compose.yml                | store.csv          | additional_sakila_data.sql |
| film_actor.csv                    | query_1_result.csv | get_customer_balance.sql   |
| film_category.csv                 | query_2_result.csv | actor.csv                  |
| film.csv                          | query_3_result.csv | address.csv                |
| inventory.csv                     |                    |                            |

2. Open pgAdmin4 and ensure that the server is connected and active.
3. In the left navigation panel, right-click on the Databases tab, click on CREATE, and Database.
4. In the pop-up, enter the Database name as pagila and click Save.
5. Ensure that auto-commit mode is on.
6. In the left navigation panel, right-click on pagila. Click the Query Tool to open a query window.
7. Open pagila-schema.sql and execute.
8. Open a second pagila query window.
9. Open pagila-insert-data.sql and execute.
10. Create an additional column within the customer table using “ALTER TABLE customer ADD COLUMN user_password text;”
11. NOTE: All users in the customer table will have [null] as the datatype
12. Once all dependencies and files have been uploaded, navigate to the terminal used to install Python dependencies and run the command "streamlit run main.py" within the app directory file path

<<<<<<< HEAD
**_Dependencies List:_**
A list of dependencies needed to run the website; please install these to your Python environment before running Streamlit
Python Dependencies: pip install streamlit pandas sqlalchemy re (python regular expression library)

**_Target Audience Context:_**
=======

***Target Audience Context:*** 
>>>>>>> 55cb704b9fd94b743a5a3b243125a65877108245

This project aims to create a digitized catalog of the Pagila database which holds records to DVD and movie rentals of a retail store. The user interface is created using steamlit, with a python bridge to a postgreSQL database server providing the data fed to the user interface.
In the context of our project, the target audience will be mainly consumers looking to rent individual movies, but will be helpful for returning customers from the two retail stores. The website will cater to individuals who prefer looking for and accessing movies online, rather than going in person to a physical store. This audience may be more middle aged or younger, as those audiences are more familiar with the other digital platforms like Netflix and Hulu. Additionally, this could cater to an audience looking to save time on finding movies because the website can show movie ratings quickly. New customers can also explore the movie catalog without having to go in person to see the selection.
Furthermore, the website helps returning customers because they can more easily explore movies based on genres from what they know they have liked. This process becomes much easier with repeat customers being able to access previous rental history. The website benefits both returning and new customers, as well as those looking for the online convenience of renting movies. The goal is for this platform to make movie rentals more accessible and convenient for customers who may be more familiar with online platforms, seek convenience, or are unable to travel to the physical location.

**_ERD of Tables within Database:_**

<br>
<img src="/assets/ERD_image.png" alt="ERD Image">
