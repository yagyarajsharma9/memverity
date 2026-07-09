def add_students(student_list, new_students):
    for student in new_students:
        student_list.append(student)
    return student_list


def add_multiple_students(student_list, more_students):
    student_list.extend(more_students)
    return student_list


def insert_student(student_list, position, student_name):
    student_list.insert(position, student_name)
    return student_list


def remove_student(student_list, student_name):
    student_list.remove(student_name)
    return student_list


def count_students(student_list):
    return len(student_list)


students = ['Ram', 'Sita']
more_students = ['Hari', 'Gita']

updated_students = add_students(students, more_students)
print("After append:", updated_students)

extra_students = ['Nabin', 'Rita']
updated_students = add_multiple_students(updated_students, extra_students)
print("After extend:", updated_students)

updated_students = insert_student(updated_students, 1, 'Bikash')
print("After insert:", updated_students)

updated_students = remove_student(updated_students, 'Sita')
print("After remove:", updated_students)

total = count_students(updated_students)
print("Total students:", total)