
import io
import sys
from typing import TextIO
from wasmtime import Store, Module, Instance

class Interpreter:
    def __init__(self, src:str, input: TextIO = sys.stdin, output: TextIO = sys.stdout):
        self.src = src
        self.pos = 0
        self.look = ""
        self.input = input
        self.output = output
        
        self.table = {}     # table for holding variable values. Unassigned default to zero.
        self.get_char()
        self.skip_white()



    def get_char(self):
        if self.pos < len(self.src):
            self.look = self.src[self.pos]
            self.pos += 1
        else:
            self.look = ""

    def get_name(self):
        if not self.look.isalpha():
            raise Exception(f"Input variable must start with an alphabet. Got {self.look}")
        name = ""
        while self.look.isalnum():
            name += self.look
            self.get_char()
        self.skip_white()
        return name
    
    def get_num(self):
        if not self.look.isdigit():
            raise Exception(f"Input must be a number. Got {self.look}")
        num = ""
        while self.look.isdigit():  # Numbers can be more than one digit
            num += self.look
            self.get_char()
        self.skip_white()
        return num
    
    def skip_white(self):
        while self.look.isspace():
            self.get_char()

    def match(self, x):
        if self.look == x:
            self.get_char()
            self.skip_white()
        else:
            raise Exception(f"{self.look} must match {x}")
        
    def emit_ln(self,s):
        self.output.write("    " + s + "\n")
    
    # def ident(self):                # Identifier: variable or function
    #     name = self.get_name()
    #     if self.look == "(":        # name is function: foo()
    #         self.match("(")
    #         self.match(")")
    #         self.emit_ln(f"call ${name}")
    #     else:
    #         self.emit_ln(f"local.get ${name}")      # name is variable: foo+

    def ident(self):
        name = self.get_name()
        return self.table.get(name, 0)  # Returns the value for key=name. Returns zero if key not found.
        
    # handles parenthesis and recursive calls "expression" method
    def factor(self):
        if self.look == "(":
            self.match("(")
            result = self.expression()
            self.match(")")
        elif self.look.isalpha():
            result = self.ident()
        else:
            result = int(self.get_num())
        return result
    
    def term(self): # "*" has higher precedence than "+". We don't need the loop inside.
        # self.emit_ln(f"i32.const {self.get_num()}")
        result = self.factor()

        while self.look in ("*", "/"):
            if self.look == "*":
                self.match("*")
                
                # self.emit_ln(f"i32.const {self.get_num()}")
                result *= self.factor()

            elif self.look == "/":
                self.match("/")

                # self.emit_ln(f"i32.const {self.get_num()}")
                result //= self.factor()

        return result


    def expression(self):

        # unary operation handling
        if self.look in ("+", "-"):       # unary check
            result = 0     # fake left side

        else:
            result = self.term()
        
        # self.emit_ln(f"i32.const {self.get_num()}") # left side print
        # self.term()

        while self.look in ("+","-"):
            if self.look == "+":
                self.match("+")
                
                # self.emit_ln(f"i32.const {self.get_num()}")
                result += self.term()

            elif self.look == "-":
                self.match("-")
                
                # self.emit_ln(f"i32.const {self.get_num()}")
                result -= self.term()
        
        return result

    def assignment(self):
        name = self.get_name()
        self.match("=")
        # self.emit_ln(f"(local ${name} i32)")    # declare variable
        
        # self.expression()
        self.table[name] = self.expression()

        # self.emit_ln(f"local.set ${name}")      # set variable
        # self.emit_ln(f"local.get ${name}")      # return it

    def interpret(self):
        # if self.look.isalpha():  # variable -> assignment -> x = 12 + 34
        #     self.assignment()
        # else:
        #     self.expression()   # number -> expression -> 12 + 34
        # instructions = self.output.getvalue()
        # return f"""(module
        # (func (export "main") (result i32)
        # {instructions})
        # )"""
        while self.look != ".":     # check the end
            if self.look == "?":
                self.match("?")
                name = self.get_name()
                self.table[name] = int(self.input.readline().strip())   # input->variable
            elif self.look == "!":
                self.match("!")
                name = self.get_name()
                self.output.write(f"{self.table.get(name, 0)}\n")       # variable->output
            else:
                self.assignment()
            self.skip_white()


# i = Interpreter("-5")
# wat = i.interpret()

# store = Store()                             # wasm runtime env. Holds memory, state, etc
# module = Module(store.engine, wat)          # text-> wasm bytecode
# instance = Instance(store, module, [])      # create instance
# main = instance.exports(store)["main"]      # gets the exported function "main" from the instance
# print(main(store))                          # calls the function and prints it

inp = io.StringIO("5\n")
out = io.StringIO()
i = Interpreter("?x y = x * 2 !y .", input = inp, output = out)
i.interpret()
print(out.getvalue())
