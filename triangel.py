# import math


class triangle:

    """
    hypotenuse: 
        for a right triangle:   c^2 = a^2 + b^2 
        for a general triangle: c^2 = a^2 + b^2 - 2abCOS(C)
                                C is the angle between sides a and b
    

    """

    def quadratic_equation(a,b,c):
        # D = math.sqrt(b*b - 4*a*c)
        D = (b*b - 4*a*c) ** 0.5   # without call math.sqrt()
        x1 = (-b + D) / (2*a)
        x2 = (-b - D) / (2*a)

        return (x1, x2)

    def find_area_by_hypotenuse(perimeter, hypotenuse):
        a_n_b = perimeter - hypotenuse
        
        return (a_n_b * a_n_b - hypotenuse*hypotenuse) / 4


if __name__ == "__main__":
    a = -1
    b = 9
    c = -16
    (x, y) = triangle.quadratic_equation(a, b, c)
    print(x, y)

    print(triangle.find_area_by_hypotenuse(16, 7))
