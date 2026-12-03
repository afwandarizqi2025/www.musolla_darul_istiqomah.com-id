MariaDB [(none)]> SHOW DATABASES;
+-------------------------+
| Database                |
+-------------------------+
| db_desa_nagrak          |
| db_dusun_nagrak         |
| db_komplek_dusun_nagrak |
| db_warkop               |
| db_warkop;              |
| information_schema      |
| mysql                   |
| performance_schema      |
| phpmyadmin              |
| test                    |
| warkop_db               |
+-------------------------+
11 rows in set (0.074 sec)

MariaDB [(none)]> CREATE DATABASE db_musholla;
Query OK, 1 row affected (0.004 sec)

MariaDB [(none)]> use db_musholla;
MariaDB [db_musholla]> CREATE TABLE users (
    ->     id INT PRIMARY KEY,
    ->     nama VARCHAR(100) NOT NULL
    -> );
Query OK, 0 rows affected (0.020 sec)

MariaDB [db_musholla]> show tables;
+-----------------------+
| Tables_in_db_musholla |
+-----------------------+
| users                 |
+-----------------------+
1 row in set (0.001 sec)

MariaDB [db_musholla]>
