package main

import (
	"math/bits"
	"os"
)

//go:noinline
func count(x uint64) int { return bits.OnesCount64(x) }

func main() { os.Exit(count(uint64(len(os.Args))) - 1) }
