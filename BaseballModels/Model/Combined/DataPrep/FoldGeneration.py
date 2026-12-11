from Model.Constants import NUM_MODEL_VARIANTS, TRAIN_TEST_RATIO

def _check_fold_parameters(N : int, M : int) -> int:
    if N < 1 or M < 1 or M % (N + 1) != 0:
        raise ValueError(f"total_training_runs ({M}) must be a positive multiple of train_test_ratio + 1 ({N + 1})")
    return M // (N + 1)

def _test_group_offsets(num_groups : int, groups_per_test : int) -> tuple[int, ...]:
    def search(chosen : tuple[int, ...], used : frozenset[int], tiled : bool) -> tuple[int, ...] | None:
        if len(chosen) == groups_per_test:
            return chosen
        for d in range(chosen[-1] + 1, num_groups):
            if tiled and any(d % groups_per_test == c % groups_per_test for c in chosen):
                continue
            new_diffs : set[int] = set()
            valid = True
            for c in chosen:
                forward = (d - c) % num_groups
                backward = (c - d) % num_groups
                # forward == backward means the pair would repeat half a cycle later
                if forward == backward or forward in used or backward in used or forward in new_diffs or backward in new_diffs:
                    valid = False
                    break
                new_diffs.update((forward, backward))
            if valid:
                result = search(chosen + (d,), used | new_diffs, tiled)
                if result is not None:
                    return result
        return None
    
    # Offsets that are all different mod groups_per_test let runs 0, groups_per_test, 2 * groups_per_test, ...
    # test every group exactly once, which is the most disjoint runs possible. Not every size has such a design
    offsets = search((0,), frozenset(), tiled=True)
    if offsets is None:
        offsets = search((0,), frozenset(), tiled=False)
    if offsets is None:
        raise ValueError(f"No fold design exists with {num_groups} groups and {groups_per_test} groups per test set "
                         f"where no two groups are tested together twice")
    return offsets

def _test_groups(N : int, M : int, C : int) -> frozenset[int]:
    offsets = _test_group_offsets(M, _check_fold_parameters(N, M))
    return frozenset((C + d) % M for d in offsets)

def GetDisjointTrainIndices(
        count : int,
        train_test_ratio : int = TRAIN_TEST_RATIO,
        total_training_runs : int = NUM_MODEL_VARIANTS) -> list[int]:
    """Run indices whose test sets share no player group (e.g. for cross-validation averaging)."""
    chosen : list[int] = []
    used : set[int] = set()
    # Multiples of groups_per_test first, since those are disjoint whenever the offsets are tiled
    groups_per_test = _check_fold_parameters(train_test_ratio, total_training_runs)
    for c in sorted(range(total_training_runs), key=lambda c: c % groups_per_test):
        groups = _test_groups(train_test_ratio, total_training_runs, c)
        if used.isdisjoint(groups):
            chosen.append(c)
            used |= groups
        if len(chosen) == count:
            return chosen
    raise ValueError(f"Only {len(chosen)} runs with disjoint test sets exist for {total_training_runs} runs "
                     f"at ratio {train_test_ratio}; {count} requested")