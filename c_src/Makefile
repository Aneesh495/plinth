CC ?= cc
CFLAGS ?= -std=c99 -Wall -Wextra -Werror -O3 -Iinclude
AR ?= ar

SRC = src/plinth_crc32c.c src/plinth_vector.c src/plinth_client.c
OBJ = $(SRC:.c=.o)
LIB = libplinth.a
DEP_DIR = build/deps
DEPS = $(patsubst src/%.o,$(DEP_DIR)/%.d,$(OBJ)) $(DEP_DIR)/test_client.d

all: $(LIB) test_client

$(LIB): $(OBJ)
	$(AR) rcs $@ $^

$(DEP_DIR):
	mkdir -p $@

src/%.o: src/%.c | $(DEP_DIR)
	$(CC) $(CFLAGS) -MMD -MP -MF $(DEP_DIR)/$*.d -c $< -o $@

test_client: tests/test_client.c $(LIB) | $(DEP_DIR)
	$(CC) $(CFLAGS) -MMD -MP -MF $(DEP_DIR)/test_client.d tests/test_client.c $(LIB) -o $@

test: test_client
	./test_client

clean:
	rm -f $(OBJ) $(DEPS) $(LIB) test_client

-include $(DEPS)

.PHONY: all test clean
