from __future__ import annotations
from typing import Optional, NamedTuple

__version__ = "0.1.1"


class FindResult(NamedTuple):
    node: Optional[Node]
    is_exact_match: bool
    bucket_empty: bool

class Node:
    def __init__(self, key, value, next_node: Optional[Node] = None, previous_node: Optional[Node] = None):
        self._key = key
        self._value = value
        self._next = next_node
        self._previous = previous_node

    def __repr__(self):
        return f"Node({self._key}, {self._value}, {self._next})"
    
    @property
    def key(self):
        return self._key
    
    @key.setter
    def key(self, new_key):
        if not isinstance(new_key, str):
            raise ValueError("Key must be a string")
        self._key = new_key
    
    @property
    def value(self):
        return self._value
    
    @value.setter
    def value(self, new_value):
        self._value = new_value

class RedisStore:
    array_size = 8
    arrayList = [None] * array_size
    array_filled = 0
    load_factor = 0
    LOAD_FACTOR_THRESHOLD = 0.7

    @classmethod
    def _find(cls, key) -> FindResult:
        """
        Finds the node with the key. If not found, returns None. 
        args:
            key (str): Key of the node you're looking for.
        
        returns:
            node (Node): Node with the key. Or null.
        """
        hash_index = cls._gethashindex(key, cls.array_size)
        if not cls._check_collision(key):
            return FindResult(None, False, True)
        else:
            current_node = cls.arrayList[hash_index]
            while current_node._key != key and current_node._next:
                current_node = current_node._next
            is_match = current_node._key == key
            return FindResult(current_node, is_match, False)

    @classmethod
    def _check_collision(cls, key):
        hash_index = cls._gethashindex(key, cls.array_size)
        return cls.arrayList[hash_index] is not None # True if index already exists. If not, false. 


    @classmethod
    def put(cls, key, value):
        if not isinstance(key, str):
            raise ValueError(f"Key type should be string only - {key}")
        if len(key.encode('utf-8')) > 100: # Size restricted to 100B
            raise Exception(f"Key can't exceed 100B - {key}")
        hash_index = cls._gethashindex(key, cls.array_size)

        result = cls._find(key)
        if result.bucket_empty: # Add key if there's no collision
            cls.arrayList[hash_index] = Node(key, value)
            cls.array_filled += 1
        elif result.is_exact_match: # update value if key already exists
            result.node._value = value
        else:
            result.node._next = Node(key, value, None, result.node) # In case of collision, add a node at the end
            cls.array_filled += 1
    
        
        cls.load_factor = cls._update_load_factor(cls.array_filled, cls.array_size)

        if cls.load_factor > cls.LOAD_FACTOR_THRESHOLD:
            cls._resize()

    @classmethod
    def _resize(cls):
        cls.array_size *= 2 # Double the class size
        node_set = []
        for x in cls.arrayList:
            if x is not None:  # Only process non-None entries
                current_node = x
                node_set.append(current_node)
                while current_node._next:
                    current_node = current_node._next
                    node_set.append(current_node)

        cls.arrayList = [None] * cls.array_size # Re-create arrayList based on the new size
        cls.array_filled = 0  # Reset count since we're re-inserting
        
        for node in node_set:
            if node is not None:  # Skip None nodes
                cls.put(node._key, node._value)
        node_set = [] # Clear out the node set

    @classmethod
    def get(cls, key):
        result = cls._find(key)
        if result.is_exact_match:
            return result.node._value
        else:
            return

    @classmethod
    def delete(cls, key):
        result = cls._find(key)

        if result.is_exact_match:
            if not result.node._previous and result.node._next:
                # Deleting head node with next node(collision case)
                next_node = result.node._next
                next_node._previous = None  # Update the new head's previous pointer
                hash_index = cls._gethashindex(result.node._key, cls.array_size)
                cls.arrayList[hash_index] = next_node
            elif not result.node._previous:
                # Deleting node with no next node
                hash_index = cls._gethashindex(result.node._key, cls.array_size)
                cls.arrayList[hash_index] = None
            elif not result.node._next: # deleting the tail node
                result.node._previous._next = None
            else:
                # Deleting middle node(collision case)
                result.node._previous._next = result.node._next # Remove the reference to the current node
                result.node._next._previous = result.node._previous
            cls.array_filled -= 1 # Decrement array filled
        else:
            raise Exception(f"Key - {key} not found")
        

    @staticmethod
    def _gethashindex(key, array_size):
        return hash(key) % array_size
    
    @staticmethod
    def _update_load_factor(array_filled, array_size):
        return array_filled / array_size

if __name__ == '__main__':
    RedisStore.put('abc', 'def')

    print(RedisStore.get('abc'))

    print(RedisStore.arrayList)

    RedisStore.put('135', 'stuart')

    RedisStore.put('132', 'friend')

    print(RedisStore.get('132'))

    print(RedisStore.arrayList)

    RedisStore.put('133', 'friend')
    print(RedisStore.get('133'))
    RedisStore.put('133', 'friendly neighbour spider man')
    print(RedisStore.get('133'))

    print(RedisStore.arrayList)
    
    print(RedisStore.load_factor)

    RedisStore.put('145', 'oohlala')
    RedisStore.put('146', 'wowowow')

    RedisStore.put('150', 'Do better')

    print(RedisStore.load_factor)