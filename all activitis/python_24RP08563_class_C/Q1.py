import pandas as pd

data = {
    "Name": ["Alice", "Bob", "Charlie", "kamana", "Hynthia", "kamaliza"],
    "Age": [25, 30, 35, 39, 22, 21],
    "City": ["Kigali", "Musanze", "Huye", "rulindo", "Bugesera", "Burera"],
    "Salary": [50000, 60000, 70000, 55000, 62000, 7000],
    "Department": ["HR", "Finance", "IT", "HR", "IT", "IT"],
    "Joining Year": [2018, 2016, 2015, 2012, 2020, 2015],
}

# a) Create a DataFrame and print it

df = pd.DataFrame(data)
print("a) DataFrame")
print(df)

# a) Check the data types of each column


print("\na) Data types of each column")
print(df.dtypes)

# b) Select only Name and Department


print("\nb) Name and Department columns")
print(df[["Name", "Department"]])

# c) Employees in the IT department


print("\nc) Employees in the IT department")
print(df[df["Department"] == "IT"])

# d) Experience column (current year = 2025)


df["Experience"] = 2025 - df["Joining Year"]
print("\nd) DataFrame with Experience column")
print(df)

# e) Replace missing values in Salary with the average salary


average_salary = df["Salary"].mean()
df["Salary"] = df["Salary"].fillna(average_salary)
print("\ne) Missing salaries replaced with the average salary")
print("Missing values left in Salary:", df["Salary"].isnull().sum())
print(df)

# f) Sort by Salary in descending order

df_sorted = df.sort_values(by="Salary", ascending=False)
print("\nf) DataFrame sorted by Salary (highest first)")
print(df_sorted)
