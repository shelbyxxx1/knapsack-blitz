"""Dispatch via a take-all fast path, packed-field capacity DP, packed-field
value DP, or bounded branch-and-bound with meet-in-the-middle fallback.
"""

import os
import sys
from array import array
from bisect import bisect_right
from functools import cmp_to_key
from itertools import accumulate


DP_COST_LIMIT = 60_000_000
SEARCH_NODE_LIMIT = 24_000


def packed_parameters(size, field_bits, cache):
    key = (size, field_bits)
    parameters = cache.get(key)
    if parameters is None:
        field_mask = (1 << field_bits) - 1
        all_bits = (1 << ((size + 1) * field_bits)) - 1
        ones = all_bits // field_mask
        parameters = (all_bits, ones, ones << (field_bits - 1), field_mask, {})
        cache[key] = parameters
    return parameters


def capacity_dp(items, capacity, total_value, cache):
    field_bits = total_value.bit_length() + 1
    all_bits, ones, bias, field_mask, low_masks = packed_parameters(
        capacity, field_bits, cache
    )
    sign_shift = field_bits - 1
    packed = 0
    # The bias 2**(fb-1) exceeds total_value, hence every field difference;
    # adding it prevents inter-field borrows and makes its bit an exact >= test.
    for weight, value in items:
        shift = weight * field_bits
        low_mask = low_masks.get(weight)
        if low_mask is None:
            low_mask = (1 << shift) - 1
            low_masks[weight] = low_mask
        candidate = (((packed << shift) + value * ones) & all_bits) & ~low_mask
        difference = packed - candidate + bias
        selection = ((difference >> sign_shift) & ones) * field_mask
        packed = candidate ^ ((packed ^ candidate) & selection)
    return (packed >> (capacity * field_bits)) & field_mask


def value_dp(items, capacity, total_value, total_weight, cache):
    offset = total_weight + 1
    if capacity + offset >= 1 << 62:
        raise ValueError("value fields would exceed their guard bits")
    all_bits, ones, bias, field_mask, low_masks = packed_parameters(
        total_value, 64, cache
    )
    packed = (offset - 1) * ones + capacity + 1
    for weight, value in items:
        shift = value * 64
        low_mask = low_masks.get(value)
        if low_mask is None:
            low_mask = (1 << shift) - 1
            low_masks[value] = low_mask
        candidate = ((((packed << shift) | low_mask) - weight * ones) & all_bits)
        candidate &= ~low_mask
        difference = packed - candidate + bias
        selection = ((difference >> 63) & ones) * field_mask
        packed = candidate ^ ((packed ^ candidate) & selection)
    fields = array("Q")
    fields.frombytes(packed.to_bytes((total_value + 1) * 8, "little"))
    if sys.byteorder != "little":
        fields.byteswap()
    for value in range(total_value, -1, -1):
        if fields[value] >= offset:
            return value
    return 0


def subset_frontier(items, capacity):
    pairs = [(0, 0)]
    for weight, value in items:
        limit = capacity - weight
        pairs += [
            (used_weight + weight, used_value + value)
            for used_weight, used_value in pairs
            if used_weight <= limit
        ]
    pairs.sort()
    maxima = list(accumulate([value for weight, value in pairs], max))
    return [
        pair
        for pair, previous in zip(pairs, [-1] + maxima)
        if pair[1] > previous
    ]


def meet_in_middle(items, capacity, best=0):
    midpoint = len(items) // 2
    right = subset_frontier(items[midpoint:], capacity)
    right_weights = [weight for weight, value in right]
    right_values = [value for weight, value in right]
    search = bisect_right
    for weight, value in subset_frontier(items[:midpoint], capacity):
        candidate = value + right_values[search(right_weights, capacity - weight) - 1]
        if candidate > best:
            best = candidate
    return best


def density_order(first, second):
    return first[0] * second[1] - first[1] * second[0]


def bounded_search(items, capacity, node_limit=SEARCH_NODE_LIMIT):
    items = sorted(items, key=cmp_to_key(density_order))
    weights = [weight for weight, value in items]
    values = [value for weight, value in items]
    prefix_weights = [0] + list(accumulate(weights))
    prefix_values = [0] + list(accumulate(values))
    count = len(items)
    best = 0
    remaining = capacity
    for weight, value in items:
        if weight <= remaining:
            remaining -= weight
            best += value
    nodes = 0
    exhausted = False
    search = bisect_right

    def visit(index, remaining, value):
        nonlocal best, nodes, exhausted
        if exhausted:
            return
        nodes += 1
        if nodes > node_limit:
            exhausted = True
            return
        if value > best:
            best = value
        if index == count or remaining == 0:
            return
        target = prefix_weights[index] + remaining
        stop = search(prefix_weights, target, index, count + 1) - 1
        bound = value + prefix_values[stop] - prefix_values[index]
        if stop == count:
            if bound > best:
                best = bound
            return
        bound += (target - prefix_weights[stop]) * values[stop] // weights[stop]
        if bound <= best:
            return
        weight = weights[index]
        if weight <= remaining:
            visit(index + 1, remaining - weight, value + values[index])
        visit(index + 1, remaining, value)

    visit(0, capacity, 0)
    if exhausted:
        return meet_in_middle(items, capacity, best)
    return best


def best_value(items, capacity, total_weight, cache):
    count = len(items)
    if count == 1:
        return items[0][1]
    if count > 4 * (capacity + 1) or count > 3000:
        groups = {}
        for weight, value in items:
            group = groups.get(weight)
            if group is None:
                groups[weight] = [value]
            else:
                group.append(value)
        items = [
            (weight, value)
            for weight, group in groups.items()
            for value in sorted(group, reverse=True)[: capacity // weight]
        ]
        count = len(items)
        total_weight = sum([weight for weight, value in items])
        if total_weight <= capacity:
            return sum([value for weight, value in items])
    total_value = sum([value for weight, value in items])
    capacity_cost = count * (capacity + 1) * (total_value.bit_length() + 1)
    value_cost = count * (total_value + 1) * 64
    if capacity + total_weight + 1 >= 1 << 62:
        value_cost = float("inf")
    if min(capacity_cost, value_cost) > DP_COST_LIMIT and count <= 34:
        return bounded_search(items, capacity)
    if capacity_cost <= value_cost:
        return capacity_dp(items, capacity, total_value, cache)
    return value_dp(items, capacity, total_value, total_weight, cache)


def solve(data):
    numbers = list(map(int, data.split()))
    position = 1
    answers = []
    cache = {}
    for case_index in range(numbers[0]):
        count = numbers[position]
        capacity = numbers[position + 1]
        position += 2
        end = position + 2 * count
        weights = numbers[position:end:2]
        values = numbers[position + 1 : end : 2]
        position = end
        if count == 0 or capacity == 0:
            answers.append("0")
            continue
        if max(weights) <= capacity and sum(weights) <= capacity:
            answers.append(str(sum(values)))
            continue
        items = [
            (weight, value)
            for weight, value in zip(weights, values)
            if weight <= capacity and value > 0
        ]
        if not items:
            answers.append("0")
            continue
        total_weight = sum([weight for weight, value in items])
        if total_weight <= capacity:
            answers.append(str(sum([value for weight, value in items])))
            continue
        answers.append(str(best_value(items, capacity, total_weight, cache)))
    return "\n".join(answers) + "\n"


def main():
    input_directory = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_directory = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    input_name = next(
        name for name in os.listdir(input_directory) if name.endswith(".in")
    )
    with open(os.path.join(input_directory, input_name), "rb") as input_file:
        result = solve(input_file.read())
    os.makedirs(output_directory, exist_ok=True)
    output_name = input_name[:-3] + ".out"
    with open(os.path.join(output_directory, output_name), "w", encoding="ascii") as output_file:
        output_file.write(result)


if __name__ == "__main__":
    main()
