
import io
from typing import TextIO
from wasmtime import Store, Module, Instance

class Compiler:
    def __init__(self, src:str, output:TextIO=None):
        self.src = src
        self.pos = 0
        self.look = ""
        self.output = output or io.StringIO()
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
    
    def ident(self):                # Identifier: variable or function
        name = self.get_name()
        if self.look == "(":        # name is function: foo()
            self.match("(")
            self.match(")")
            self.emit_ln(f"call ${name}")
        else:
            self.emit_ln(f"local.get ${name}")      # name is variable: foo+
        
    # handles parenthesis and recursive calls "expression" method
    def factor(self):
        if self.look == "(":
            self.match("(")
            self.expression()
            self.match(")")
        elif self.look.isalpha():
            self.ident()
        else:
            self.emit_ln(f"i32.const {self.get_num()}")
    
    def term(self): # "*" has higher precedence than "+". We don't need the loop inside.
        # self.emit_ln(f"i32.const {self.get_num()}")
        self.factor()

        while self.look in ("*", "/"):
            if self.look == "*":
                self.match("*")
                
                # self.emit_ln(f"i32.const {self.get_num()}")
                self.factor()

                self.emit_ln(f"i32.mul")
            elif self.look == "/":
                self.match("/")

                # self.emit_ln(f"i32.const {self.get_num()}")
                self.factor()

                self.emit_ln(f"i32.div_s")


    def expression(self):

        # unary operation handling
        if self.look in ("+", "-"):       # unary check
            self.emit_ln("i32.const 0")     # fake left side

        else:
            self.term()
        
        # self.emit_ln(f"i32.const {self.get_num()}") # left side print
        # self.term()

        while self.look in ("+","-"):
            if self.look == "+":
                self.match("+")
                
                # self.emit_ln(f"i32.const {self.get_num()}")
                self.term()

                self.emit_ln("i32.add")

            elif self.look == "-":
                self.match("-")
                
                # self.emit_ln(f"i32.const {self.get_num()}")
                self.term()

                self.emit_ln("i32.sub")

    def assignment(self):
        name = self.get_name()
        self.match("=")
        self.emit_ln(f"(local ${name} i32)")    # declare variable
        self.expression()
        self.emit_ln(f"local.set ${name}")      # set variable
        self.emit_ln(f"local.get ${name}")      # return it

    def compile(self):
        if self.look.isalpha():  # variable -> assignment -> x = 12 + 34
            self.assignment()
        else:
            self.expression()   # number -> expression -> 12 + 34
        instructions = self.output.getvalue()
        return f"""(module
        (func (export "main") (result i32)
        {instructions})
        )"""

c = Compiler("-5")
# c = Compiler("(3+5)*2-8/4")
# c = Compiler("3 + 5 * 2")
# c = Compiler("x = 12 + 34")
wat = c.compile()

store = Store()                             # wasm runtime env. Holds memory, state, etc
module = Module(store.engine, wat)          # text-> wasm bytecode
instance = Instance(store, module, [])      # create instance
main = instance.exports(store)["main"]      # gets the exported function "main" from the instance
print(main(store))                          # calls the function and prints it
