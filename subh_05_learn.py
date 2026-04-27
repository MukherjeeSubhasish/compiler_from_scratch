"""
We will add control flows here—
if, while, for
New concepts— block, generate_loop_labels, do_if, do_while, do_for etc
"""

import io
from typing import TextIO
from wasmtime import Store, Module, Instance

class Compiler:
    def __init__(self, src:str, output:TextIO=None):
        self.src = src
        self.pos = 0
        self.look = ""
        self.output = output or io.StringIO()
        self.loopcount = 0      # new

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
    
    def generate_loop_labels(self): # generate unique labes for each loop
        self.loopcount += 1
        return {
            "loop": f"$loop{self.loopcount}",           # marks the top of the loop
            "break": f"$breakloop{self.loopcount}",     # marks the exit
            "var": f"$loopvar{self.loopcount}",         # stores the loopcounter variable
            "limit": f"$looplimit{self.loopcount}"      # stores the upper bound for "for" loops
        }

    def condition(self):        # condition check if/for/while
        self.emit_ln("<condition>")

    def other(self):            # implement 'if' now keep everything in the 'other' block
        self.emit_ln(self.get_name())

    def block(self,breakloop_label: str = ""):          # implement condition blocks
        while self.look not in ("e", "l", "u", ""):     # placeholder other conditions: end, else, until
            if self.look == "i":                        # only handles "if" for now
                self.do_if(breakloop_label)             # do_if can have break. Which loop to break?
            elif self.look == "w":                      
                self.do_while()
            elif self.look == "p":
                self.do_loop()
            elif self.look == "r":
                self.do_repeat()
            elif self.look == "d":
                self.do_do()
            elif self.look == "f":
                self.do_for()
            elif self.look == "b":
                self.do_break(breakloop_label)
            else:
                self.other()                            # something like assignment. Can't contain break

    def do_if(self,breakloop_label):
        self.match("i")     # Already know we are executing "if"
        self.condition()
        self.emit_ln("if")
        self.block(breakloop_label)
        if(self.look=="l"):
            self.match("l")
            self.emit_ln("else")
            self.block(breakloop_label)
        self.match("e")
        self.emit_ln("end")

    def do_while(self):
        self.match("w")
        loop_labels = self.generate_loop_labels()       # return start, end, i, counter
        self.emit_ln(f"loop {loop_labels['loop']}")     # start pointer
        self.emit_ln(f"block {loop_labels['break']}")   # end pointer
        self.condition()                                # 
        self.emit_ln("i32.eqz")                         # check if condition fails
        self.emit_ln(f"br_if {loop_labels['break']}")   # return 1: exit while loop
        self.block(loop_labels["break"])                # execute block: pass it's own break-label down
        self.emit_ln(f"br {loop_labels['loop']}")       # natural end- to go while start
        self.match("e")                                 # check end
        self.emit_ln("end")                             # exit block
        self.emit_ln("end")                             # exit loop

    def do_loop(self):
        self.match("p")         # char "p" for do_loop. do_while without a condition check
        loop_labels = self.generate_loop_labels()
        self.emit_ln(f"loop {loop_labels['loop']}")     # start-pointer
        self.emit_ln(f"block {loop_labels['break']}")   # end-pointer
        self.block(loop_labels["break"])                # execute block... break happens here
        self.emit_ln(f"br {loop_labels['loop']}")       # return to top always
        self.match("e")                                 # finds end
        self.emit_ln("end")                             # block end
        self.emit_ln("end")                             # do_loop end

    # Diffference with do-while: condition is checked at the end
    # So the body always runs at least once
    # It loops back if the condition is false(opposite of while)
    def do_repeat(self):        
        self.match("r")
        loop_labels = self.generate_loop_labels()
        self.emit_ln(f"loop {loop_labels['loop']}")
        self.emit_ln(f"block {loop_labels['break']}")
        self.block(loop_labels["break"])
        self.match('u')
        self.condition()
        self.emit_ln("i32.eqz")
        self.emit_ln(f"br_if {loop_labels['loop']}")    # keep repeating if condition is true
        self.emit_ln('end')
        self.emit_ln('end')

    # d <expression> <body> e
    # do_do —> it runs a loop N times
    # <expression> gives us the count
    def do_do(self):
        self.match("d")
        loop_labels = self.generate_loop_labels()
        self.expression()                                   # returns loop_counter N
        self.emit_ln(f"local.set {loop_labels['var']}")     # store the value of N
        self.emit_ln(f"loop {loop_labels['loop']}")
        self.emit_ln(f"block {loop_labels['break']}")

        self.emit_ln(f"local.get {loop_labels['var']}")     # fetch counter
        self.emit_ln("i32.const 1")
        self.emit_ln("i32.sub")                             # decrement counter
        self.emit_ln(f"local.set {loop_labels['var']}")     # update counter 

        self.block(loop_labels['break'])
        self.match("e")

        self.emit_ln(f"local.get {loop_labels['var']}")
        self.emit_ln("i32.const 0") 
        self.emit_ln("i32.gt_s")                            # check counter > 0
        self.emit_ln(f"br_if {loop_labels['loop']}")        # goto start if counter > 0
        self.emit_ln("end")
        self.emit_ln("end")

    # f <name> = <expression> <expression> <body> e
    def do_for(self):
        self.match("f")
        loop_labels = self.generate_loop_labels()
        self.get_name()
        self.match("=")
        
        self.expression()       # expression - 1
        self.emit_ln("i32.const 1")
        self.emit_ln("i32.sub")
        self.emit_ln(f"local.set {loop_labels['var']}")     # store var

        self.expression()
        self.emit_ln(f"local.set {loop_labels['limit']}")   # store limit
        self.emit_ln(f"loop {loop_labels['loop']}")
        self.emit_ln(f"block {loop_labels['break']}")

        self.emit_ln(f"local.get {loop_labels['var']}")     # increment 'var' & var>limit condition check
        self.emit_ln("i32.const 1")
        self.emit_ln("i32.add")
        self.emit_ln(f"local.tee {loop_labels['var']}")
        self.emit_ln(f"local.get {loop_labels['limit']}")
        self.emit_ln("i32.ge_s")
        self.emit_ln(f"br_if {loop_labels['break']}")

        self.block(loop_labels['break'])                    # block execution
        self.emit_ln(f"br {loop_labels['loop']}")           # goto start after the block execution
        self.match("e")     
        self.emit_ln("end")
        self.emit_ln("end")

    def do_break(self, breakloop_label: str):
        if breakloop_label == "":
            self.abort("No loop to break from")
        self.match("b")
        self.emit_ln(f"br {breakloop_label}")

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
        # if self.look.isalpha():  # variable -> assignment -> x = 12 + 34
        #     self.assignment()
        # else:
        #     self.expression()   # number -> expression -> 12 + 34
        # instructions = self.output.getvalue()
        # return f"""(module
        # (func (export "main") (result i32)
        # {instructions})
        # )"""

        self.block()
        instructions = self.output.getvalue()
        return f"""(module
        (func (export "main")
        {instructions})
        )"""

# c = Compiler("-5")
# c = Compiler("(3+5)*2-8/4")
# c = Compiler("3 + 5 * 2")
# c = Compiler("x = 12 + 34")
# c = Compiler("i l e")
# c = Compiler("w e")
# c = Compiler("p e")
# c = Compiler("r u")
# c = Compiler("d5 e")
# c = Compiler("fx=5 9 e")    # for <name> = <var> <limit> end
c = Compiler("p b e")

# wat = c.compile()
c.compile()

# store = Store()                             # wasm runtime env. Holds memory, state, etc
# module = Module(store.engine, wat)          # text-> wasm bytecode
# instance = Instance(store, module, [])      # create instance
# main = instance.exports(store)["main"]      # gets the exported function "main" from the instance

# # print(main(store))
# main(store)

print(c.output.getvalue())