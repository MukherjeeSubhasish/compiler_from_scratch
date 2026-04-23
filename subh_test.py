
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

    def get_char(self):
        if self.pos < len(self.src):
            self.look = self.src[self.pos]
            self.pos += 1
        else:
            self.look = ""
    
    def get_num(self):
        if not self.look.isdigit():
            raise Exception(f"Input must be a number. Got {self.look}")
        num = self.look     # Need to save it before the pointer increment
        self.get_char()
        return num
    
    def match(self, x):
        if self.look == x:
            self.get_char()
        else:
            raise Exception(f"{self.look} must match {x}")
        
    def emit_ln(self,s):
        self.output.write("    " + s + "\n")
        
    # handles parenthesis and recursive calls "expression" method
    def factor(self):
        if self.look == "(":
            self.match("(")
            self.expression()
            self.match(")")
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
        # self.emit_ln(f"i32.const {self.get_num()}") # left side print
        self.term()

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
    
    def compile(self):
        self.expression()
        instructions = self.output.getvalue()
        return f"""(module
        (func (export "main") (result i32)
        {instructions})
        )"""


c = Compiler("(3+5)*2-8/4")
wat = c.compile()

store = Store()                             # wasm runtime env. Holds memory, state, etc
module = Module(store.engine, wat)          # text-> wasm bytecode
instance = Instance(store, module, [])      # create instance
main = instance.exports(store)["main"]      # gets the exported function "main" from the instance
print(main(store))                          # calls the function and prints it
